"""환경이 MDP 03의 판의 끝과 reward를 지키는지 검사한다."""

import math

import numpy as np
from fly_model import FlyParams
from flytracker_mdp import OBS_NAMES, EnvConfig, FlyTrackerEnv
from flytracker_mdp.record import FRAME_KEYS
from flytracker_mdp.world import Room
from gymnasium.utils.env_checker import check_env

HOVER = FlyParams(redraw_rate=0.0, speed_mean=0.0, speed_sd=0.0, speed_min=0.0)  # 제자리에 떠 있는 초파리
STILL = np.zeros(2)


def _seed_on_sight_line(env: FlyTrackerEnv) -> int:
    """시작할 때 초파리가 시선 위에 놓이는 seed. pitch가 한계에서 잘리면 시선에서 벗어날 수 있다."""
    for seed in range(100):
        _, info = env.reset(seed=seed)
        if info["sight_dist"] < 1e-9:
            return seed
    raise AssertionError("시선 위에서 시작하는 seed가 없다")


def test_gymnasium_check_env():
    check_env(FlyTrackerEnv(), skip_render_check=True)


def test_reset_starts_in_view_with_zero_rates():
    env = FlyTrackerEnv()
    for seed in range(30):
        obs, info = env.reset(seed=seed)
        assert info["visible"]
        assert obs.shape == (len(OBS_NAMES),)
        assert env.aimer.w_yaw == 0.0 and env.aimer.w_pitch == 0.0


def test_hovering_fly_on_sight_line_gets_full_reward_until_truncated():
    cfg = EnvConfig(fly=HOVER)
    env = FlyTrackerEnv(cfg)
    env.reset(seed=_seed_on_sight_line(env))
    full = cfg.reward_scale * cfg.dt * cfg.frame_skip  # c·Δ
    for step in range(1, 1000):
        _, reward, terminated, truncated, _ = env.step(STILL)
        assert not terminated
        assert math.isclose(reward, full, rel_tol=1e-9)
        if truncated:
            break
    assert truncated and step == 500  # 10초 = 0.02초 × 500


def test_reward_at_distance_sigma_is_e_to_minus_one():
    """시선에서 σ만큼 떨어진 초파리는 몫이 e^-1배다."""
    cfg = EnvConfig(fly=HOVER)
    env = FlyTrackerEnv(cfg)
    env.reset(seed=_seed_on_sight_line(env))
    r, _, f = env.aimer.basis
    distance = float(np.linalg.norm(env.fly.pos - env.aimer.pos))  # 방 안에 있는 시작 거리를 그대로 쓴다
    env.fly.pos = env.aimer.pos + f * distance + r * cfg.reward_sigma
    _, reward, _, _, info = env.step(STILL)
    assert math.isclose(info["sight_dist"], cfg.reward_sigma, rel_tol=1e-9)
    assert math.isclose(reward, cfg.reward_scale * cfg.dt * cfg.frame_skip * math.exp(-1.0), rel_tol=1e-9)


def test_leaving_the_view_terminates_and_stops_reward():
    big = Room(width=40.0, height=40.0, depth=40.0)  # 벽이 초파리를 돌려세우지 않게 넓힌 방
    cfg = EnvConfig(room=big, fly=FlyParams(redraw_rate=0.0))
    env = FlyTrackerEnv(cfg)
    env.reset(seed=0)
    r, _, _ = env.aimer.basis
    env.fly.vel = r * 1.0  # 화면 가로 방향으로 1m/s
    for _ in range(500):
        _, reward, terminated, truncated, info = env.step(STILL)
        if terminated:
            break
    assert terminated and not truncated
    assert not info["visible"]
    assert reward <= cfg.reward_scale * cfg.dt + 1e-12  # 나간 조각의 몫은 더하지 않는다


def test_reward_stays_between_zero_and_c_delta():
    cfg = EnvConfig()
    env = FlyTrackerEnv(cfg)
    rng = np.random.default_rng(5)
    full = cfg.reward_scale * cfg.dt * cfg.frame_skip
    for seed in range(20):
        env.reset(seed=seed)
        done = False
        while not done:
            _, reward, terminated, truncated, _ = env.step(rng.uniform(-1, 1, size=2))
            assert 0.0 <= reward <= full + 1e-12
            done = terminated or truncated


def test_state_has_ten_values_and_snapshot_has_frame_keys():
    env = FlyTrackerEnv()
    env.reset(seed=0)
    assert env.state().shape == (10,)
    assert set(env.snapshot()) == set(FRAME_KEYS)


def test_same_seed_same_episode():
    returns = []
    for _ in range(2):
        env = FlyTrackerEnv()
        env.reset(seed=7)
        total, done = 0.0, False
        while not done:
            _, reward, terminated, truncated, _ = env.step(np.array([0.2, -0.1]))
            total += reward
            done = terminated or truncated
        returns.append((total, env.steps))
    assert returns[0] == returns[1]
