"""초파리가 위치와 속도만 기억하는지, 방 안에 머무는지 검사한다."""

import math

import numpy as np
from fly_model import Fly, FlyParams
from flytracker_mdp.world import Room

DT = 0.01
BIG_ROOM = Room(width=1000.0, height=1000.0, depth=1000.0)  # 벽 규칙이 끼지 않게 벽을 멀리 둔다


def _straight_runs(seed: int, flies: int, slices: int) -> np.ndarray:
    """초파리마다 조각마다 속도를 새로 뽑았는지 적은 표 (flies × slices)."""
    rng = np.random.default_rng(seed)
    redrawn = np.zeros((flies, slices), dtype=bool)
    for i in range(flies):
        fly = Fly(FlyParams(), rng)
        fly.reset(BIG_ROOM.center, [0.3, 0.0, 0.0])
        for j in range(slices):
            before = fly.vel.copy()
            fly.step(DT, BIG_ROOM)
            redrawn[i, j] = not np.array_equal(before, fly.vel)
    return redrawn


def test_redraw_does_not_depend_on_time_flown_straight():
    """u초 안에 새로 뽑지 않을 확률이, 지금까지 곧게 난 시간과 상관없이 e^(-k*u)이다."""
    k = FlyParams().redraw_rate
    gap, window = 50, 30  # 0.5초 곧게 난 뒤, 0.3초 동안
    redrawn = _straight_runs(seed=0, flies=4000, slices=gap + window)
    expected = math.exp(-k * window * DT)

    fresh = ~redrawn[:, :window].any(axis=1)  # 방금 출발한 초파리
    assert abs(fresh.mean() - expected) < 0.025

    straight = ~redrawn[:, :gap].any(axis=1)  # 0.5초 동안 한 번도 새로 뽑지 않은 초파리
    later = ~redrawn[straight, gap:].any(axis=1)
    assert straight.sum() > 1000
    assert abs(later.mean() - expected) < 0.04


def test_redraw_rate_per_slice():
    redrawn = _straight_runs(seed=1, flies=1000, slices=200)
    expected = 1.0 - math.exp(-FlyParams().redraw_rate * DT)
    assert abs(redrawn.mean() - expected) < 0.1 * expected


def test_stays_inside_the_room():
    room = Room()
    rng = np.random.default_rng(2)
    fly = Fly(FlyParams(), rng)
    fly.reset(room.center, fly.random_velocity())
    for _ in range(20_000):
        fly.step(DT, room)
        assert room.contains(fly.pos)
        assert fly.speed <= FlyParams().speed_max + 1e-12


def test_same_seed_same_path():
    room = Room()
    paths = []
    for _ in range(2):
        rng = np.random.default_rng(3)
        fly = Fly(FlyParams(), rng)
        fly.reset(room.center, fly.random_velocity())
        for _ in range(1000):
            fly.step(DT, room)
        paths.append(fly.pos.copy())
    assert np.array_equal(paths[0], paths[1])


def test_hovering_fly_does_not_move():
    room = Room()
    hover = FlyParams(redraw_rate=0.0, speed_mean=0.0, speed_sd=0.0, speed_min=0.0)
    fly = Fly(hover, np.random.default_rng(4))
    fly.reset(room.center, fly.random_velocity())
    for _ in range(100):
        fly.step(DT, room)
    assert np.allclose(fly.pos, room.center)
