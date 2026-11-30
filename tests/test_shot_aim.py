"""쏘는 동안의 조준만 바꾸는 wrapper 와 player (#108)."""

import numpy as np
import pytest

from flytracker.env import OBS, EnvConfig, FlyChaseEnv
from flytracker.players import ShotAimPlayer, baseline_player
from flytracker.wrappers import ShotAim, ShotFocus, Takeover, make_env, shot_tracker, shot_turn


class Fixed:
    """늘 같은 행동을 내는 player. fire 가 True 면 방아쇠를 당긴다."""

    def __init__(self, fire: bool):
        self.fire = fire
        self.resets = 0

    def reset(self):
        self.resets += 1

    def act(self, obs):
        return np.array([0.3, -0.2, 1.0 if self.fire else -1.0])


def visible_obs(shot: float):
    obs, _ = FlyChaseEnv(EnvConfig()).reset(seed=0)
    o = np.array(obs, dtype=float)
    o[OBS["visible"]] = 1.0
    o[OBS["uv"]] = [0.2, -0.1]
    o[OBS["shot"]] = shot
    return o


def test_outside_a_shot_the_base_action_is_kept():
    cfg = EnvConfig()
    o = visible_obs(shot=0.0)
    a = shot_turn(o, [0.3, -0.2, -1.0], [1.0, 1.0], shot_tracker(cfg), 0.5)
    assert np.allclose(a, [0.3, -0.2, -1.0])


@pytest.mark.parametrize("shot,fire", [(0.0, 1.0), (0.6, -1.0)])
def test_in_a_shot_the_turn_is_the_tracker_plus_the_correction(shot, fire):
    cfg = EnvConfig()
    tracker = shot_tracker(cfg)
    o = visible_obs(shot=shot)
    track = np.asarray(tracker.track(o), dtype=float)[:2]
    zero = shot_turn(o, [0.3, -0.2, fire], [0.0, 0.0], tracker, 0.5)
    assert np.allclose(zero[:2], track) and zero[2] == fire
    moved = shot_turn(o, [0.3, -0.2, fire], [1.0, -1.0], tracker, 0.05)
    assert np.allclose(moved[:2], np.clip(track + [0.05, -0.05], -1, 1))


def test_an_unseen_fly_keeps_the_base_action():
    cfg = EnvConfig()
    o = visible_obs(shot=0.6)
    o[OBS["visible"]] = 0.0
    assert np.allclose(shot_turn(o, [0.3, -0.2, 1.0], [1.0, 1.0], shot_tracker(cfg), 0.5), [0.3, -0.2, 1.0])


def test_wrapper_and_player_play_the_same_episode():
    cfg = EnvConfig()
    rng = np.random.default_rng(0)
    corrections = rng.uniform(-1, 1, size=(600, 2))

    class Replay:
        def __init__(self):
            self.i = 0

        def predict(self, obs, deterministic=True):
            self.i += 1
            return corrections[self.i - 1], None

    env = make_env(cfg, shot_base=baseline_player(cfg), shot_scale=0.05)
    assert isinstance(env, ShotAim) and env.action_space.shape == (2,)
    obs, _ = env.reset(seed=3)
    rewards_a, done, i = [], False, 0
    while not done:
        obs, r, term, trunc, _ = env.step(corrections[i])
        rewards_a.append(r)
        i += 1
        done = term or trunc

    raw = FlyChaseEnv(cfg)
    player = ShotAimPlayer(Replay(), baseline_player(cfg), shot_tracker(cfg), scale=0.05)
    player.reset()
    obs, _ = raw.reset(seed=3)
    rewards_b, done = [], False
    while not done:
        obs, r, term, trunc, _ = raw.step(player.act(obs))
        rewards_b.append(r)
        done = term or trunc
    assert rewards_a == rewards_b


def test_reset_resets_the_base():
    base = Fixed(fire=False)
    env = ShotAim(FlyChaseEnv(EnvConfig()), base, 0.1)
    env.reset(seed=0)
    env.reset(seed=1)
    assert base.resets == 2


def test_shot_base_refuses_other_action_options():
    cfg = EnvConfig()
    with pytest.raises(ValueError):
        make_env(cfg, shot_base=baseline_player(cfg), shot_scale=0.1, control="accel")


def test_takeover_covers_start_to_start_plus_steps_after_a_firing():
    t = Takeover(3, 5)
    got = [t.step(i == 0) for i in range(12)]
    assert got == [False] * 3 + [True] * 5 + [False] * 4


def test_takeover_is_extended_by_a_firing_inside_it():
    t = Takeover(3, 5)
    got = [t.step(i in (0, 6)) for i in range(16)]  # the second firing is inside the first window: 6 + 3 + 5 = 14
    assert got == [False] * 3 + [True] * 11 + [False] * 2
    t.reset()
    assert [t.step(False) for _ in range(4)] == [False] * 4


def test_in_a_takeover_step_the_turn_is_the_policy_action():
    cfg = EnvConfig()
    o = visible_obs(shot=0.0)
    a = shot_turn(o, [0.3, -0.2, -1.0], [0.7, -2.0], shot_tracker(cfg), 0.0, own=True)
    assert np.allclose(a, [0.7, -1.0, -1.0])
    o[OBS["visible"]] = 0.0
    assert np.allclose(shot_turn(o, [0.3, -0.2, -1.0], [0.7, -0.5], shot_tracker(cfg), 0.0, own=True), [0.3, -0.2, -1.0])


def test_takeover_wrapper_and_player_play_the_same_episode():
    cfg = EnvConfig()
    actions = np.random.default_rng(1).uniform(-1, 1, size=(600, 2))

    class Replay:
        def __init__(self):
            self.i = 0

        def predict(self, obs, deterministic=True):
            self.i += 1
            return actions[self.i - 1], None

    env = make_env(cfg, shot_base=baseline_player(cfg), shot_takeover=(3, 15))
    obs, _ = env.reset(seed=3)
    rewards_a, done, i = [], False, 0
    while not done:
        obs, r, term, trunc, _ = env.step(actions[i])
        rewards_a.append(r)
        i += 1
        done = term or trunc

    raw = FlyChaseEnv(cfg)
    player = ShotAimPlayer(Replay(), baseline_player(cfg), shot_tracker(cfg), takeover=(3, 15))
    player.reset()
    obs, _ = raw.reset(seed=3)
    rewards_b, done = [], False
    while not done:
        obs, r, term, trunc, _ = raw.step(player.act(obs))
        rewards_b.append(r)
        done = term or trunc
    assert rewards_a == rewards_b

    plain = make_env(cfg, shot_base=baseline_player(cfg), shot_scale=0.0)
    obs, _ = plain.reset(seed=3)
    rewards_c, done = [], False
    while not done:
        obs, r, term, trunc, _ = plain.step(np.zeros(2))
        rewards_c.append(r)
        done = term or trunc
    assert rewards_a != rewards_c  # the takeover changed the episode


def test_focus_gives_only_takeover_steps_and_the_error_as_reward():
    cfg = EnvConfig()
    tracker = shot_tracker(cfg)
    env = make_env(cfg, shot_base=baseline_player(cfg), shot_takeover=(3, 15), shot_focus=True)
    assert isinstance(env, ShotFocus)
    obs, _ = env.reset(seed=3)
    core = env.unwrapped
    steps, done = 0, False
    while not done:
        assert env.env.peek()  # every observation handed out is one the policy acts on
        t_before = core.t
        obs, r, term, trunc, _ = env.step(np.asarray(tracker.track(np.asarray(obs, dtype=float)), dtype=float)[:2])
        assert -1.0 <= r <= 0.0 and core.t > t_before
        steps += 1
        done = term or trunc
    assert 0 < steps < round(cfg.max_seconds / cfg.dt)


def test_focus_with_the_rule_in_the_window_plays_the_plain_takeover_episode():
    cfg = EnvConfig()
    tracker = shot_tracker(cfg)

    class Rule:
        def predict(self, obs, deterministic=True):
            return np.asarray(tracker.track(np.asarray(obs, dtype=float)), dtype=float)[:2], None

    focus = make_env(cfg, shot_base=baseline_player(cfg), shot_takeover=(3, 15), shot_focus=True)
    obs, _ = focus.reset(seed=5)
    done = False
    while not done:
        obs, _, term, trunc, info = focus.step(Rule().predict(obs)[0])
        done = term or trunc
    raw = FlyChaseEnv(cfg)
    player = ShotAimPlayer(Rule(), baseline_player(cfg), shot_tracker(cfg), takeover=(3, 15))
    player.reset()
    o, _ = raw.reset(seed=5)
    done = False
    while not done:
        o, _, term, trunc, info_b = raw.step(player.act(o))
        done = term or trunc
    assert info["t"] == info_b["t"] and info["captured"] == info_b["captured"]


def test_focus_needs_a_takeover():
    cfg = EnvConfig()
    with pytest.raises(ValueError):
        make_env(cfg, shot_base=baseline_player(cfg), shot_scale=0.1, shot_focus=True)
