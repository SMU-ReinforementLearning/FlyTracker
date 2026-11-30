"""Issue #108: play a v2 run with the takeover window filled by a fixed, untrained policy.

usage (from the repo root):
  python docs/issues/feature/108-feature-shot-phase-aimer-net/measure_takeover.py <v2 run> --takeover 3,15 --policy rule|zero|noise [--seed 30000] [--episodes 100]

v2 aims and the rule fires; during a shot the rule tracker turns; from START steps after the firing step, for STEPS
steps, the turn is the policy's output alone (`flytracker.wrappers.Takeover`):
  rule  - the rule tracker's own turn (must reproduce v2 + shot-rule wherever the window lies inside shots, and shows
          what the rule tracker does when it also keeps the aim after the shot)
  zero  - no turn at all
  noise - a uniform random pair in [-1, 1] each step
Prints capture rate and mean time (10 s when not captured). With --out it also writes the files of #91's
`measure_v7.py` (episodes.csv, shots.csv, gate.csv, meta.json), which is how the baseline "v2 + flee-rule" is measured.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location("measure_v7", ROOT / "docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/measure_v7.py")
m91 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m91)
m72 = m91.m72

from _common import add_env_args, config_from_args  # noqa: E402

from flytracker import ENV_VERSION, load_opponent  # noqa: E402
from flytracker.env import FlyChaseEnv  # noqa: E402
from flytracker.players import ShotAimPlayer, baseline_player  # noqa: E402
from flytracker.wrappers import shot_tracker  # noqa: E402


class Fixed:
    def __init__(self, kind: str, tracker, seed: int):
        self.kind, self.tracker, self.rng = kind, tracker, np.random.default_rng(seed)

    def predict(self, obs, deterministic=True):
        if self.kind == "rule":
            return np.asarray(self.tracker.track(np.asarray(obs, dtype=float)), dtype=float)[:2], None
        if self.kind == "zero":
            return np.zeros(2), None
        return self.rng.uniform(-1.0, 1.0, size=2), None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    add_env_args(p)
    p.add_argument("--takeover", required=True)
    p.add_argument("--policy", choices=("rule", "zero", "noise"), required=True)
    p.add_argument("--episodes", type=int, default=100)
    p.add_argument("--seed", type=int, default=30_000)
    p.add_argument("--out", default=None)
    args = p.parse_args()
    cfg = config_from_args(args)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        base = load_opponent(args.base, "aimer", cfg)
    takeover = tuple(int(x) for x in args.takeover.split(","))
    player = ShotAimPlayer(Fixed(args.policy, shot_tracker(cfg), 0), base.player, shot_tracker(cfg), takeover=takeover)
    estimator = baseline_player(cfg).policy
    env = FlyChaseEnv(cfg)
    caught, time, episodes, shots = 0, 0.0, [], []
    for i in range(args.episodes):
        ep, ep_shots = m72.run_episode(env, player, estimator, args.seed + i)
        ep.update(grazes=env.grazes, wall_shots=env.wall_shots)
        episodes.append(ep)
        shots.extend(ep_shots)
        caught += int(ep["captured"])
        time += ep["time_s"] if ep["captured"] else cfg.max_seconds
    if args.out:
        gate = [{"id": e["seed"], "capture": e["captured"], "time": e["time_s"] if e["captured"] else cfg.max_seconds,
                 "misfires": e["misfires"], "grazes": e["grazes"], "wall_shots": e["wall_shots"]} for e in episodes]
        out = Path(args.out)
        m72.write_csv(out / "episodes.csv", m91.EPISODE_COLUMNS, episodes)
        m72.write_csv(out / "shots.csv", m72.SHOT_COLUMNS, shots)
        m72.write_csv(out / "gate.csv", m91.GATE_COLUMNS, gate)
        meta = {
            "envVersion": ENV_VERSION,
            "argv": [a if not Path(a).is_dir() else Path(a).name for a in sys.argv[1:]],  # no local paths
            "seeds": [args.seed, args.seed + args.episodes - 1],
            "aimer": {"label": base.label + "+takeover-" + args.policy, "fire": "rule", "takeover": list(takeover),
                      "baseSha256": hashlib.sha256((Path(args.base) / "model.zip").read_bytes()).hexdigest()},
            "env": cfg.to_dict(),
        }
        (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{Path(args.base).parent.name} takeover {args.takeover} {args.policy}: capture {caught / args.episodes:.3f} time {time / args.episodes:.3f} s (seeds {args.seed}-{args.seed + args.episodes - 1})")


if __name__ == "__main__":
    main()
