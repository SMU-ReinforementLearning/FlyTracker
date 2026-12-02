"""초파리. 기억하는 것은 위치와 속도뿐이다.

MDP 03의 전제 4를 따른다. 초파리는 곧게 날다가, 조각 dt마다 확률 1 - e^(-k*dt)로 속도를 새로 뽑는다.
이 확률은 지금까지 곧게 난 시간과 상관이 없다. 그래서 그 뒤는 지금의 위치와 속도만으로 정해진다.

새 속도의 분포와 벽 앞에서 안쪽으로 방향을 바꾸는 규칙은 저장소 맨 위 flytracker/fly.py에서 가져왔다.
두 규칙 모두 지금의 위치와 속도, 그리고 그 자리에서 새로 뽑는 난수만 쓴다.

이 파일은 environment의 파일을 부르지 않는다. 환경이 초파리를 부르므로, 거꾸로 부르면 import가 서로 물린다.
방(room)은 contains, clamp, center, size를 가진 객체를 받는다. 환경의 world.Room이 그것이다.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FlyParams:
    # 속도를 새로 뽑는 빠르기 k (1/s). 옛 초파리의 평균 직선 구간 0.21m를 평균 속도 0.33m/s로 나눈
    # 평균 직선 시간 약 0.65초에서 어림했다.
    redraw_rate: float = 1.5
    # 새로 뽑을 때 지금 방향에서 수평으로 도는 각. Muijres et al. 2015: 93 ± 27°, 20~180°
    turn_mean_deg: float = 93.0
    turn_sd_deg: float = 27.0
    turn_min_deg: float = 20.0
    turn_max_deg: float = 180.0
    climb_sd: float = 0.2  # 새 진행 방향의 y 성분에 더하는 잡음 (옛 값, 가정)
    max_climb: float = 0.4  # 진행 방향의 y 성분 상한 (옛 값, 가정)
    # 새 빠르기 (m/s). Reynolds & Frye 2007의 구간 속도 285mm/s와 356mm/s를 구간 수로 평균한 값이 0.33이다
    speed_mean: float = 0.33
    speed_sd: float = 0.19
    speed_min: float = 0.05
    speed_max: float = 1.0
    wall_lookahead: float = 0.3  # m. 이만큼 앞이 벽 안쪽 여백 밖이면 방 안쪽으로 방향을 바꾼다
    wall_margin: float = 0.15  # m


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.zeros_like(v)


def _rotate_about_y(v: np.ndarray, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([c * v[0] + s * v[2], v[1], -s * v[0] + c * v[2]])


class Fly:
    """위치 pos (m)와 속도 vel (m/s)만 가진 초파리. 좌표는 환경의 방 좌표다."""

    def __init__(self, params: FlyParams, rng: np.random.Generator):
        self.p = params
        self.rng = rng
        self.pos = np.zeros(3)
        self.vel = np.zeros(3)

    @property
    def speed(self) -> float:
        return float(np.linalg.norm(self.vel))

    @property
    def heading(self) -> np.ndarray:
        """진행 방향의 단위 벡터. 멈춰 있으면 0 벡터다."""
        return _unit(self.vel)

    def reset(self, pos, vel) -> None:
        self.pos = np.array(pos, dtype=float)
        self.vel = np.array(vel, dtype=float)

    def step(self, dt: float, room) -> None:
        """한 조각 dt를 진행한다."""
        p = self.p
        if self.rng.random() < 1.0 - math.exp(-p.redraw_rate * dt):
            self.vel = self.new_direction() * self.new_speed()
        ahead = self.pos + self.heading * p.wall_lookahead
        if not room.contains(ahead, margin=p.wall_margin):
            self.vel = self.toward_inside(room) * self.speed
        self.pos, hit = room.clamp(self.pos + self.vel * dt, margin=0.02)
        # 안전장치. 벽 앞에서 늦게 돌았으면 벽에 닿은 축의 속도를 뒤집는다
        self.vel = np.where(hit, -self.vel, self.vel)

    def random_velocity(self) -> np.ndarray:
        """판을 시작할 때의 속도. 방향은 아무 쪽이고 오르내림은 max_climb 안이다."""
        d = _unit(np.array([self.rng.normal(), self.rng.normal() * 0.2, self.rng.normal()]))
        return self.limit_climb(d) * self.new_speed()

    def new_direction(self) -> np.ndarray:
        """지금 방향에서 무작위 쪽으로 도는 새 방향."""
        p = self.p
        deg = float(np.clip(self.rng.normal(p.turn_mean_deg, p.turn_sd_deg), p.turn_min_deg, p.turn_max_deg))
        side = 1.0 if self.rng.random() < 0.5 else -1.0
        d = _rotate_about_y(self.heading, side * math.radians(deg))
        d[1] = d[1] + self.rng.normal(0.0, p.climb_sd)
        return self.limit_climb(_unit(d))

    def new_speed(self) -> float:
        p = self.p
        return float(np.clip(self.rng.normal(p.speed_mean, p.speed_sd), p.speed_min, p.speed_max))

    def toward_inside(self, room) -> np.ndarray:
        """방 가운데 둘레의 무작위 점으로 가는 방향."""
        inner = room.center + self.rng.uniform(-0.5, 0.5, size=3) * room.size / 2
        return self.limit_climb(_unit(inner - self.pos))

    def limit_climb(self, d: np.ndarray) -> np.ndarray:
        """방향의 y 성분을 max_climb 안으로 줄인다."""
        c = self.p.max_climb
        if abs(d[1]) <= c:
            return d
        horiz = np.array([d[0], 0.0, d[2]])
        if not horiz.any():
            horiz = np.array([1.0, 0.0, 0.0])
        horiz = _unit(horiz) * math.sqrt(1 - c * c)
        return _unit(horiz + np.array([0.0, math.copysign(c, d[1]), 0.0]))
