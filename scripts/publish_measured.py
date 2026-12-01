"""올린 실행에 여러 seed 로 잰 결과와, 그 가운데 기준으로 고른 에피소드를 더한다.

예: python scripts/publish_measured.py 2026-11-17_235946_rule-baseline --measured <폴더>/episodes.csv --aimer baseline
    python scripts/publish_measured.py 2026-11-18_000001_rule-sac-beam-assist-s0 --measured <폴더>/episodes.csv --aimer runs/<모델 실행>
    python scripts/publish_measured.py 2026-11-18_000058_neural-nostim-baseline --measured <폴더>/episodes.csv

올린 실행에는 에피소드가 seed 순서로 앞의 몇 개만 있다. 그 몇 개로 낸 포획률은 견줄 근거가 못 된다.
이 스크립트는 따로 잰 결과(에피소드마다 한 줄인 CSV)를 published/<실행>/measured.json 으로 옮긴다.
프레임이 없는 숫자라서 200개라도 십여 KB 다. viewer 는 이 파일이 있으면 포획률과 포획 시간을 여기서 낸다.

--aimer 를 주면 잰 결과에서 에피소드를 골라 그 seed 로 다시 돌리고, 프레임을 episodes/picked/ 에 저장한다.
고르는 기준은 가장 빠른 포획, 가운데 포획, 가장 느린 포획, 놓친 것, 오발이 가장 많은 것이다(flytracker/record.py 의 pick_seeds).
다시 돌린 결과가 CSV 의 줄과 다르면 아무것도 쓰지 않고 멈춘다. 환경은 seed 가 같으면 같은 에피소드를 내지만,
학습한 모델은 컴퓨터가 다르면 끝자리가 달라져 에피소드가 갈릴 수 있다. 그때는 잰 컴퓨터에서 돌린다.

CSV 에는 seed, captured, time_s, shots, misfires 열이 있어야 한다. #69 와 #72 의 episodes.csv 가 이 모양이다.
환경 옵션(--fly-model, --no-stimulus 등)은 올린 실행을 만들 때와 같게 준다. 올린 실행의 config.json 과 다르면 멈춘다.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from _common import add_env_args, config_from_args  # noqa: E402
from record_match import describe, play  # noqa: E402

from flytracker import EpisodeRecorder, load_opponent  # noqa: E402
from flytracker.env import FlyChaseEnv  # noqa: E402
from flytracker.record import add_picked_episodes, pick_seeds, write_measured  # noqa: E402

COLUMNS = ("seed", "captured", "time_s", "shots", "misfires")


def read_rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"{path} 에 없는 열: {', '.join(missing)}")
        return [
            {"seed": int(r["seed"]), "captured": r["captured"] == "1", "time": float(r["time_s"]),
             "shots": int(r["shots"]), "misfires": int(r["misfires"])}
            for r in reader
        ]


def differs(row: dict, summary: dict) -> str | None:
    """다시 돌린 에피소드가 잰 줄과 어디서 다른지. 같으면 None."""
    got = {"captured": summary["captured"], "time": summary["duration"], "shots": summary["shots"], "misfires": summary["misfires"]}
    for key, value in got.items():
        same = abs(value - row[key]) < 1e-3 if key == "time" else value == row[key]
        if not same:
            return f"{key} 잰 값 {row[key]}, 다시 돌린 값 {value}"
    return None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", help="올린 실행의 id (published/ 아래 폴더 이름)")
    p.add_argument("--measured", required=True, help="에피소드마다 한 줄인 CSV")
    p.add_argument("--aimer", default=None, help="baseline 또는 model.zip 과 config.json 이 있는 실행 폴더. 주면 에피소드를 골라 다시 돌린다")
    add_env_args(p)
    p.add_argument("--dest", default="published")
    args = p.parse_args()

    dest = Path(args.dest) / Path(args.run).name
    run_id = dest.name
    try:
        config = json.loads((dest / "config.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"{dest} 에 올린 실행이 없다")
    cfg = config_from_args(args)
    env_now = json.loads(json.dumps(cfg.to_dict()))  # tuple 이 list 가 되도록 파일에 적힌 모양으로 맞춘다
    changed = sorted(k for k in env_now.keys() | config["env"].keys() if env_now.get(k) != config["env"].get(k))
    if changed:
        sys.exit(f"환경 옵션이 {dest / 'config.json'} 의 env 와 다르다({', '.join(changed)}). 올린 실행을 만들 때와 같은 옵션을 준다")

    source = Path(args.measured)
    rows = read_rows(source)
    by_seed = {r["seed"]: r for r in rows}
    if len(by_seed) != len(rows):
        sys.exit(f"{source} 에 같은 seed 가 두 번 나온다")

    items = []
    if args.aimer:
        try:
            aimer = load_opponent(args.aimer, "aimer", cfg)
        except (ValueError, FileNotFoundError) as e:
            p.error(str(e))
        *_, algo_cfg, meta, _ = describe(args.aimer, aimer, cfg)
        if algo_cfg != config["algo"]:
            sys.exit(f"--aimer 가 {dest / 'config.json'} 의 algo 와 다르다. 올린 실행을 만든 조준기를 준다")
        env = EpisodeRecorder(FlyChaseEnv(cfg), meta=meta)
        for name, seed in pick_seeds(rows):
            episode = play(env, aimer.player, seed)
            diff = differs(by_seed[seed], episode["summary"])
            if diff:
                sys.exit(f"seed {seed} 을 다시 돌린 결과가 잰 줄과 다르다: {diff}. 아무것도 쓰지 않았다")
            items.append((name, episode))
            print(f"{name}: seed {seed}, captured={episode['summary']['captured']} duration={episode['summary']['duration']}")

    measured = write_measured(args.dest, run_id, rows, source.as_posix(), cfg.max_seconds)
    files = [measured, *(add_picked_episodes(args.dest, run_id, items) if items else [])]
    caught = sum(r["captured"] for r in rows)
    size = sum(f.stat().st_size for f in files)
    print(f"{dest}: 잰 에피소드 {len(rows)}개(포획 {caught}개), 고른 에피소드 {len(items)}개, {size / 1024:.0f} KB 를 썼다.")


if __name__ == "__main__":
    main()
