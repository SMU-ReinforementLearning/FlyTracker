"""Gymnasium 환경. MDP 03의 state, action, 전이, reward를 계산한다.

state는 열 개다. 카메라의 방향 yaw와 pitch, 각속도 w_yaw와 w_pitch (rad, rad/s), 초파리의 위치 셋과
속도 셋 (방 좌표, m와 m/s)이다. agent가 받는 관측은 yaw를 sin과 cos로 나눈 열한 개다.
yaw는 한 바퀴를 돌면 같은 방향이라, 각도를 그대로 넣으면 359°와 1°가 멀리 떨어지기 때문이다.

action은 각가속도 둘이다. −1~1이 −720~720 °/s²다 (aimer.AimerLimits).
step 한 번은 결정 간격 Δ = dt × frame_skip (기본 0.01초 × 2 = 0.02초)이고, 그동안 action을 유지한다.

판의 끝은 둘이다. 초파리가 화면 밖으로 나가면 그 조각에서 terminated이고, 이것이 03의 s_end다.
10초가 지나면 truncated다. 03의 MDP에는 10초의 끝이 없으므로, 학습은 truncated를 끝으로 배우지 않는다.

reward는 조각마다 시선에서 초파리까지의 수직 거리 d로 센다.

    R = c * Σ_조각 dt * exp(-d / σ)

시선은 카메라 자리에서 바라보는 방향으로 뻗은 반직선이다. σ는 reward_sigma, c는 reward_scale이다.
reward는 0부터 c*Δ까지이고, 초파리가 화면을 나간 조각부터는 더하지 않는다.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import gymnasium as gym
import numpy as np
from fly_model.fly import Fly, FlyParams
from gymnasium import spaces

from .aimer import ACTION_DIM, Aimer, AimerLimits
from .camera import CameraIntrinsics, project
from .geometry import yaw_pitch_of
from .world import Room

# 환경 버전. 실행마다 config.json의 envVersion에 적힌다.
# 7까지는 저장소 맨 위 flytracker/env.py의 환경이다.
# 8: MDP 03을 따르는 새 환경. state, action, 판의 끝, reward, 초파리를 새로 정했다.
ENV_VERSION = 8

OBS_NAMES = ("yaw_sin", "yaw_cos", "pitch", "w_yaw", "w_pitch", "fly_x", "fly_y", "fly_z", "fly_vx", "fly_vy", "fly_vz")
OBS_DIM = len(OBS_NAMES)


@dataclass(frozen=True)
class EnvConfig:
    room: Room = field(default_factory=Room)
    camera: CameraIntrinsics = field(default_factory=CameraIntrinsics)
    aimer: AimerLimits = field(default_factory=AimerLimits)
    fly: FlyParams = field(default_factory=FlyParams)
    turret_pos: tuple[float, float, float] = (0.0, 0.1, 0.0)  # m. 카메라 자리. 바닥 정가운데, 회전축 높이 0.1m
    dt: float = 0.01  # s. 물리 조각
    frame_skip: int = 2  # 결정 간격 하나에 든 조각 수. Δ = dt × frame_skip
    max_seconds: float = 10.0  # 이만큼 지나면 truncated
    reward_sigma: float = 0.05  # m. reward의 눈금 σ
    reward_scale: float = 50.0  # reward에 곱하는 상수 c
    min_start_distance: float = 1.5  # m. 시작할 때 초파리와 카메라 사이의 최소 거리

    def to_dict(self) -> dict:
        return asdict(self)


class FlyTrackerEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, config: EnvConfig | None = None):
        super().__init__()
        self.config = config or EnvConfig()
        cfg = self.config
        if not cfg.room.contains(np.asarray(cfg.turret_pos, dtype=float)):
            raise ValueError(f"turret_pos {cfg.turret_pos} 가 방 밖이다")
        self.action_space = spaces.Box(-1.0, 1.0, shape=(ACTION_DIM,), dtype=np.float32)
        max_pitch = math.radians(cfg.aimer.max_pitch_deg)
        max_w_yaw = math.radians(cfg.aimer.max_yaw_rate_deg)
        max_w_pitch = math.radians(cfg.aimer.max_pitch_rate_deg)
        v, lo, hi = cfg.fly.speed_max, cfg.room.lo, cfg.room.hi
        low = [-1.0, -1.0, -max_pitch, -max_w_yaw, -max_w_pitch, lo[0], lo[1], lo[2], -v, -v, -v]
        high = [1.0, 1.0, max_pitch, max_w_yaw, max_w_pitch, hi[0], hi[1], hi[2], v, v, v]
        self.observation_space = spaces.Box(np.array(low, dtype=np.float32), np.array(high, dtype=np.float32), dtype=np.float32)
        self.aimer = Aimer(cfg.aimer)
        self.fly: Fly | None = None
        self.t = 0.0
        self.steps = 0
        self.ended = False  # 초파리가 화면 밖으로 나갔다 (s_end)
        self._proj = None
        self._sight_dist = 0.0

    # Gymnasium API

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        """초파리를 방 안의 무작위 자리에 두고, 카메라가 초파리를 바라보게 한다. 각속도는 0이다."""
        super().reset(seed=seed)
        cfg, rng = self.config, self.np_random
        aimer_pos = np.asarray(cfg.turret_pos, dtype=float)
        self.fly = Fly(cfg.fly, rng)
        for _ in range(1000):
            fly_pos = cfg.room.sample(rng, margin=0.4)
            if np.linalg.norm(fly_pos - aimer_pos) < cfg.min_start_distance:
                continue
            self.fly.reset(fly_pos, np.zeros(3))
            self.fly.vel = self.fly.random_velocity()
            yaw, pitch = yaw_pitch_of(fly_pos - aimer_pos)
            self.aimer.reset(aimer_pos, yaw, pitch)
            self._update_vision()
            if self._proj.visible:  # pitch가 한계에서 잘려 화면 밖이면 자리를 다시 뽑는다
                break
        else:
            raise RuntimeError("초파리가 화면 안에 드는 시작 자리를 찾지 못했다")
        self.t = 0.0
        self.steps = 0
        self.ended = False
        return self._observation(), self._info()

    def step(self, action):
        cfg = self.config
        a = np.clip(np.asarray(action, dtype=float).reshape(ACTION_DIM), -1.0, 1.0)
        reward = 0.0
        for _ in range(cfg.frame_skip):
            self.aimer.step(a, cfg.dt)
            self.fly.step(cfg.dt, cfg.room)
            self.t += cfg.dt
            self._update_vision()
            if not self._proj.visible:  # s_end. 이 조각부터는 reward를 더하지 않는다
                self.ended = True
                break
            reward += cfg.reward_scale * cfg.dt * math.exp(-self._sight_dist / cfg.reward_sigma)
        self.steps += 1
        terminated = self.ended
        truncated = (not terminated) and self.t >= cfg.max_seconds - 1e-9
        return self._observation(), float(reward), terminated, truncated, self._info()

    # state와 기록

    def state(self) -> np.ndarray:
        """MDP 03의 state 열 개. yaw, pitch, w_yaw, w_pitch, 초파리 위치 셋, 속도 셋."""
        a, f = self.aimer, self.fly
        return np.array([a.yaw, a.pitch, a.w_yaw, a.w_pitch, *f.pos, *f.vel])

    def snapshot(self) -> dict:
        """viewer가 그리는 값. record.FRAME_KEYS의 16항목이다."""
        proj = self._proj
        return {
            "t": self.t,
            "fly": self.fly.pos.tolist(),
            "flyHeading": self.fly.heading.tolist(),
            "aimerC": self.aimer.pos.tolist(),
            "aimerLook": self.aimer.look.tolist(),
            "aimerAngles": [self.aimer.yaw, self.aimer.pitch],
            "visible": proj.visible,
            "uv": proj.uv.tolist() if proj.in_front else [0.0, 0.0],
            "angleErrDeg": math.degrees(proj.angle_error),
            "beamDistMm": self._sight_dist * 1000,  # 시선까지의 수직 거리 d (mm)
            "distance": proj.distance,
            # 발사가 없는 환경이라 아래 다섯은 늘 같다. viewer가 읽는 항목이라 남긴다
            "alarmed": False,
            "captureProgress": 0.0,
            "firing": False,
            "shots": 0,
            "misfires": 0,
        }

    # 내부 계산

    def _update_vision(self) -> None:
        """화면 안인지와, 시선에서 초파리까지의 수직 거리를 계산한다."""
        cfg = self.config
        self._proj = project(self.fly.pos, self.aimer.pos, self.aimer.look, cfg.camera, self.aimer.basis)
        along = max(0.0, float((self.fly.pos - self.aimer.pos) @ self.aimer.look))
        closest = self.aimer.pos + self.aimer.look * along
        self._sight_dist = float(np.linalg.norm(self.fly.pos - closest))

    def _observation(self) -> np.ndarray:
        a, f = self.aimer, self.fly
        o = np.array([math.sin(a.yaw), math.cos(a.yaw), a.pitch, a.w_yaw, a.w_pitch, *f.pos, *f.vel])
        return np.clip(o, self.observation_space.low, self.observation_space.high).astype(np.float32)

    def _info(self) -> dict:
        proj = self._proj
        return {
            "t": self.t,
            "visible": proj.visible,
            "sight_dist": self._sight_dist,
            "distance": proj.distance,
            "angle_error_deg": math.degrees(proj.angle_error),
        }
