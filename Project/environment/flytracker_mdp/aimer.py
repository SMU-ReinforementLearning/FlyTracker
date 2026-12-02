"""카메라(조준기). 방 안의 정해진 자리에서 방향만 돌린다.

MDP 03의 전제 3과 5절을 따른다. state는 방향 (yaw, pitch)과 각속도 (w_yaw, w_pitch)이고,
action은 각가속도다. 한 조각 dt 동안 각가속도 a가 일정하면 03의 식대로

    w' = w + a*dt,    s' = s + w*dt + a*dt^2/2

이다. 코드는 방향을 조각의 처음과 끝 각속도의 평균으로 옮긴다. 각속도가 한계에 닿지 않으면
(w + w')/2 * dt = w*dt + a*dt^2/2 이라 위의 식과 같다.

03이 정하지 않고 남긴 선택은 AimerLimits에 모았다. 각가속도의 범위, 각속도의 한계, pitch의 한계다.
pitch가 한계에 닿으면 바깥쪽 각속도를 0으로 두는 것은 03이 고른 규칙이다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .geometry import aim_basis, look_dir, wrap_angle

ACTION_NAMES = ("yaw_accel", "pitch_accel")
ACTION_DIM = len(ACTION_NAMES)


@dataclass(frozen=True)
class AimerLimits:
    max_accel_deg: float = 720.0  # °/s². action의 ±1이 이 각가속도다
    max_yaw_rate_deg: float = 180.0  # °/s. 각속도가 여기에 닿으면 더 오르지 않는다
    max_pitch_rate_deg: float = 120.0  # °/s
    # pitch의 한계 (°). ±90°에 닿으면 화면이 방향을 하나로 정하지 못한다 (MDP 01의 Theorem 1)
    max_pitch_deg: float = 89.0


class Aimer:
    """자리 pos는 reset 때 정하고 움직이지 않는다. 각도는 rad, 각속도는 rad/s다."""

    def __init__(self, limits: AimerLimits):
        self.limits = limits
        self.pos = np.zeros(3)
        self.yaw = 0.0
        self.pitch = 0.0
        self.w_yaw = 0.0
        self.w_pitch = 0.0

    def reset(self, pos, yaw: float, pitch: float) -> None:
        """자리와 방향을 정하고 각속도를 0으로 둔다."""
        max_pitch = math.radians(self.limits.max_pitch_deg)
        self.pos = np.array(pos, dtype=float)
        self.yaw = wrap_angle(yaw)
        self.pitch = float(np.clip(pitch, -max_pitch, max_pitch))
        self.w_yaw = 0.0
        self.w_pitch = 0.0

    @property
    def look(self) -> np.ndarray:
        """바라보는 방향의 단위 벡터. 시선은 pos에서 이 방향으로 뻗는다."""
        return look_dir(self.yaw, self.pitch)

    @property
    def basis(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """카메라의 오른쪽 r, 위 u, 앞 f."""
        return aim_basis(self.yaw, self.pitch)

    def step(self, action, dt: float) -> None:
        """한 조각 dt 동안 각가속도 action을 유지한다. action은 −1~1의 두 값이다."""
        lim = self.limits
        a = np.clip(np.asarray(action, dtype=float).reshape(ACTION_DIM), -1.0, 1.0) * math.radians(lim.max_accel_deg)
        max_yaw_rate = math.radians(lim.max_yaw_rate_deg)
        max_pitch_rate = math.radians(lim.max_pitch_rate_deg)
        max_pitch = math.radians(lim.max_pitch_deg)

        w_yaw = float(np.clip(self.w_yaw + a[0] * dt, -max_yaw_rate, max_yaw_rate))
        self.yaw = wrap_angle(self.yaw + (self.w_yaw + w_yaw) / 2 * dt)
        self.w_yaw = w_yaw

        w_pitch = float(np.clip(self.w_pitch + a[1] * dt, -max_pitch_rate, max_pitch_rate))
        pitch = self.pitch + (self.w_pitch + w_pitch) / 2 * dt
        if pitch >= max_pitch:  # 한계에 닿으면 그 높이에 두고 바깥쪽 각속도를 0으로 한다
            pitch = max_pitch
            w_pitch = min(w_pitch, 0.0)
        elif pitch <= -max_pitch:
            pitch = -max_pitch
            w_pitch = max(w_pitch, 0.0)
        self.pitch = pitch
        self.w_pitch = w_pitch
