"""잰 결과(measured.json)와 고른 에피소드. 고르는 규칙, 쓰는 함수, 그리고 published/ 에 올라간 실제 파일을 본다."""
import json
from pathlib import Path

import pytest

from flytracker import RunStore
from flytracker.record import MEASURED_FORMAT, PICK_TAG, PICKS, add_picked_episodes, pick_seeds, publish_run, write_measured

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / "published"


def row(seed, captured, time, misfires=0, shots=1):
    return {"seed": seed, "captured": captured, "time": time, "shots": shots, "misfires": misfires}


def episode(seed, captured=True):
    return {"format": "flytracker.episode/1", "meta": {"seed": seed}, "summary": {"frames": 1, "captured": captured}, "frames": {"t": [0.0]}}


def published_run(tmp_path):
    store = RunStore(tmp_path / "runs")
    run = store.create_run("test", "rule-baseline", "continuous", {"env": {}, "algo": {"name": "rule-baseline"}})
    for i in range(3):
        run.save_episode(episode(10000 + i), "baseline")
    publish_run(tmp_path / "runs", run.id, tmp_path / "published")
    return run.id


def test_picks_cover_the_five_criteria():
    rows = [row(1, True, 5.0), row(2, True, 1.0), row(3, True, 9.0, misfires=1), row(4, False, 10.0), row(5, True, 3.0, misfires=4), row(6, True, 4.0)]
    # 포획한 것을 시간순으로 놓으면 seed 2, 5, 6, 1, 3 이다
    assert pick_seeds(rows) == [("fastest", 2), ("median", 6), ("slowest", 3), ("timeout", 4), ("most-misfires", 5)]


def test_picks_break_ties_by_seed_and_never_repeat_an_episode():
    rows = [row(7, True, 2.0, misfires=3), row(3, True, 2.0, misfires=3), row(9, False, 10.0), row(8, False, 10.0)]
    # 시간이 같으면 seed 가 작은 쪽이 앞이다. 가운데와 오발 최다는 앞에서 이미 고른 seed 3 이라 빠진다
    assert pick_seeds(rows) == [("fastest", 3), ("slowest", 7), ("timeout", 8)]


def test_picks_skip_criteria_with_no_episode():
    assert pick_seeds([row(1, True, 2.0)]) == [("fastest", 1)]
    assert pick_seeds([row(1, False, 10.0), row(2, False, 10.0, misfires=2)]) == [("timeout", 1), ("most-misfires", 2)]
    assert pick_seeds([]) == []


def test_write_measured_sorts_by_seed_and_needs_a_published_run(tmp_path):
    run_id = published_run(tmp_path)
    path = write_measured(tmp_path / "published", run_id, [row(2, 0, 10.0), row(1, 1, 3.5, misfires=2, shots=3)], "data/episodes.csv", 10.0)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {
        "format": MEASURED_FORMAT,
        "source": "data/episodes.csv",
        "missTime": 10.0,
        "episodes": [
            {"seed": 1, "captured": True, "time": 3.5, "shots": 3, "misfires": 2},
            {"seed": 2, "captured": False, "time": 10.0, "shots": 1, "misfires": 0},
        ],
    }
    with pytest.raises(FileNotFoundError):
        write_measured(tmp_path / "published", "no-such-run", [row(1, 1, 1.0)], "x", 10.0)
    with pytest.raises(ValueError):
        write_measured(tmp_path / "published", run_id, [], "x", 10.0)


def test_picked_episodes_are_added_once_and_leave_the_rest(tmp_path):
    run_id = published_run(tmp_path)
    dest = tmp_path / "published" / run_id
    before = json.loads((dest / "episodes.json").read_text(encoding="utf-8"))["episodes"]

    add_picked_episodes(tmp_path / "published", run_id, [("fastest", episode(20002)), ("timeout", episode(20004, False)), ("slowest", episode(20009))])
    add_picked_episodes(tmp_path / "published", run_id, [("fastest", episode(20002)), ("timeout", episode(20004, False))])  # 다시 돌려도 쌓이지 않는다

    manifest = json.loads((dest / "episodes.json").read_text(encoding="utf-8"))["episodes"]
    assert manifest[:3] == before
    picked = manifest[3:]
    assert [(e["tag"], e["pick"], e["seed"]) for e in picked] == [(PICK_TAG, "fastest", 20002), (PICK_TAG, "timeout", 20004)]
    assert sorted(p.name for p in (dest / "episodes" / PICK_TAG).iterdir()) == ["ep_000.json", "ep_001.json"]
    for e in picked:
        assert json.loads((tmp_path / "published" / e["file"]).read_text(encoding="utf-8"))["meta"]["seed"] == e["seed"]
    assert json.loads((dest / "run.json").read_text(encoding="utf-8"))["episodeCount"] == 5

    with pytest.raises(ValueError):
        add_picked_episodes(tmp_path / "published", run_id, [("best", episode(1))])


def _measured_files():
    return sorted(PUBLISHED.glob("*/measured.json"))


def test_published_measured_files_are_complete():
    for path in _measured_files():
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["format"] == MEASURED_FORMAT, path
        assert (ROOT / data["source"]).is_file(), f"{path}: source {data['source']} 가 저장소에 없다"
        seeds = [e["seed"] for e in data["episodes"]]
        assert seeds == sorted(set(seeds)) and seeds, path
        for e in data["episodes"]:
            assert set(e) == {"seed", "captured", "time", "shots", "misfires"}, path
            assert e["captured"] or e["time"] == data["missTime"], f"{path}: 놓친 seed {e['seed']} 의 시간이 missTime 이 아니다"


def test_published_picked_episodes_match_the_measured_rows():
    """고른 에피소드는 잰 결과의 그 seed 와 같은 결과여야 하고, 고르는 규칙이 낸 목록과 같아야 한다."""
    checked = 0
    for run_dir in sorted(p for p in PUBLISHED.iterdir() if (p / "episodes.json").is_file()):
        manifest = json.loads((run_dir / "episodes.json").read_text(encoding="utf-8"))["episodes"]
        picked = [e for e in manifest if e["tag"] == PICK_TAG]
        if not picked:
            continue
        assert (run_dir / "measured.json").is_file(), f"{run_dir.name}: 고른 에피소드가 있는데 measured.json 이 없다"
        rows = json.loads((run_dir / "measured.json").read_text(encoding="utf-8"))["episodes"]
        by_seed = {r["seed"]: r for r in rows}
        assert [(e["pick"], e["seed"]) for e in picked] == pick_seeds(rows), run_dir.name
        for e in picked:
            assert e["pick"] in PICKS
            r, s = by_seed[e["seed"]], e["summary"]
            assert (s["captured"], s["shots"], s["misfires"]) == (r["captured"], r["shots"], r["misfires"]), f"{run_dir.name} seed {e['seed']}"
            assert abs(s["duration"] - r["time"]) < 1e-3, f"{run_dir.name} seed {e['seed']}"
            assert (PUBLISHED / e["file"]).is_file()
            checked += 1
    if _measured_files():
        assert checked > 0
