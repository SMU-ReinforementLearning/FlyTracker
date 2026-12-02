"""기록이 viewer가 읽는 에피소드 파일 형식을 지키는지 검사한다."""

import json

import numpy as np
from flytracker_mdp import ENV_VERSION, EnvConfig, EpisodeRecorder, FlyTrackerEnv, RunStore
from flytracker_mdp.record import EPISODE_FORMAT, FRAME_KEYS


def _play(env, seed):
    env.reset(seed=seed)
    done = False
    while not done:
        _, _, terminated, truncated, _ = env.step(np.zeros(2))
        done = terminated or truncated
    return env.last_episode


def test_episode_has_every_frame_key_with_one_value_per_step():
    env = EpisodeRecorder(FlyTrackerEnv(), meta={"policy": "still"})
    ep = _play(env, seed=0)
    n = ep["summary"]["frames"]
    assert ep["format"] == EPISODE_FORMAT
    assert n == env.unwrapped.steps + 1  # 시작 직후 프레임이 하나 더 있다
    for key in FRAME_KEYS + ("reward",):
        assert len(ep["frames"][key]) == n
    assert ep["summary"]["end"] in ("exit", "timeout")
    assert ep["meta"]["policy"] == "still"
    assert ep["meta"]["rewardSigma"] == EnvConfig().reward_sigma


def test_end_is_exit_when_the_fly_leaves_the_view():
    env = EpisodeRecorder(FlyTrackerEnv())
    for seed in range(20):
        ep = _play(env, seed)
        if ep["summary"]["end"] == "exit":
            assert ep["frames"]["visible"][-1] is False
            return
    raise AssertionError("20판 동안 초파리가 한 번도 화면을 나가지 않았다")


def test_run_store_writes_files_the_viewer_reads(tmp_path):
    env = EpisodeRecorder(FlyTrackerEnv())
    ep = _play(env, seed=1)
    store = RunStore(tmp_path / "runs")
    run = store.create_run("still", "still", "continuous", {"env": env.unwrapped.config.to_dict()})
    rel = run.save_episode(ep, "step_0000000")
    saved = json.loads((tmp_path / "runs" / rel).read_text(encoding="utf-8"))
    assert saved["summary"] == ep["summary"]
    index = json.loads((tmp_path / "runs" / "index.json").read_text(encoding="utf-8"))
    assert index["runs"][0]["episodeCount"] == 1
    config = json.loads((run.dir / "config.json").read_text(encoding="utf-8"))
    assert config["envVersion"] == ENV_VERSION
    assert config["env"]["reward_sigma"] == EnvConfig().reward_sigma
