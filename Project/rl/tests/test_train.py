"""train.py가 작은 설정으로 끝까지 돌고, 평가 판과 모델을 runs/에 남기는지 검사한다."""

import importlib.util
import json
from pathlib import Path

TRAIN_PY = Path(__file__).resolve().parents[1] / "train.py"


def _load_train():
    spec = importlib.util.spec_from_file_location("train", TRAIN_PY)
    train = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(train)
    return train


def test_short_training_writes_eval_episodes_and_models(tmp_path):
    train = _load_train()
    train.MAX_EPISODES = 4
    train.EVAL_EVERY = 2
    train.EVAL_SEEDS = [10_000]
    train.BATCH_SIZE = 8
    train.BUFFER_SIZE = 1000
    train.HIDDEN = 16
    train.train_sac(runs_dir=tmp_path / "runs")

    index = json.loads((tmp_path / "runs" / "index.json").read_text(encoding="utf-8"))
    run_dir = tmp_path / "runs" / index["runs"][0]["id"]
    manifest = json.loads((run_dir / "episodes.json").read_text(encoding="utf-8"))
    tags = sorted({e["tag"] for e in manifest["episodes"]})
    assert len(tags) == 3  # 판 0, 판 2, 그리고 끝에서 한 번
    assert tags[0] == "step_0000000"
    assert len(list((run_dir / "checkpoints").glob("*.pt"))) == 3
    assert (run_dir / "actor.pt").is_file()
    config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
    assert config["env"]["reward_sigma"] == train.REWARD_SIGMA
    assert config["env"]["reward_scale"] == train.REWARD_SCALE


def _small(train):
    train.EVAL_EVERY = 2
    train.EVAL_SEEDS = [10_000]
    train.BATCH_SIZE = 8
    train.BUFFER_SIZE = 1000
    train.HIDDEN = 16


def test_resume_continues_the_same_run(tmp_path):
    """나눠 돌린 학습이 같은 run 폴더에서 step 수와 겪은 일의 모음을 이어 받는다."""
    import torch

    train = _load_train()
    _small(train)
    train.MAX_STEPS = 150
    train.train_sac(runs_dir=tmp_path / "runs")
    index = json.loads((tmp_path / "runs" / "index.json").read_text(encoding="utf-8"))
    run_dir = tmp_path / "runs" / index["runs"][0]["id"]
    first = torch.load(run_dir / "state.pt")
    assert first["total_steps"] >= 150

    train.RESUME_FROM = str(run_dir)
    train.MAX_STEPS = first["total_steps"] + 150
    train.train_sac(runs_dir=tmp_path / "runs")
    second = torch.load(run_dir / "state.pt")
    assert second["total_steps"] >= first["total_steps"] + 150
    assert second["episode"] > first["episode"]
    assert len(second["buffer"]["rewards"]) > len(first["buffer"]["rewards"])
    index = json.loads((tmp_path / "runs" / "index.json").read_text(encoding="utf-8"))
    assert len(index["runs"]) == 1  # 새 run을 만들지 않고 같은 폴더에 이어 쌓는다
    steps = sorted({int(e["tag"][5:]) for e in json.loads((run_dir / "episodes.json").read_text(encoding="utf-8"))["episodes"]})
    assert steps[-1] == second["total_steps"]


def test_resume_refuses_a_different_setting(tmp_path):
    train = _load_train()
    _small(train)
    train.MAX_STEPS = 50
    train.train_sac(runs_dir=tmp_path / "runs")
    index = json.loads((tmp_path / "runs" / "index.json").read_text(encoding="utf-8"))
    train.RESUME_FROM = str(tmp_path / "runs" / index["runs"][0]["id"])
    train.REWARD_SIGMA = 0.01
    try:
        train.train_sac(runs_dir=tmp_path / "runs")
    except ValueError:
        return
    raise AssertionError("설정이 다른데 이어 학습을 막지 않았다")
