"""Issue #108: measure a v2 run with the shot phase taken over, without any trained shot network.

usage (from the repo root):
  python docs/issues/feature/108-feature-shot-phase-aimer-net/measure_shot.py <v2 run> --out <dir>
  python docs/issues/feature/108-feature-shot-phase-aimer-net/measure_shot.py <v2 run> --out <dir> --noise-scale 0.05 --seed 30000 --episodes 100

Without `--noise-scale` the correction is zero: v2 aims and the rule fires; from the step that fires until the shot
ends the rule tracker turns (`flytracker.wrappers.shot_turn`). This is the probe of #106 (commit b94f164) and the
second baseline of this issue's gate.

With `--noise-scale S` the correction is S times a uniform random pair in [-1, 1], drawn anew each step from
`--noise-seed`. It shows how large a correction an untrained policy may add before the shot is lost; it is used to
choose the scale before training and is not a gate measurement.

Writes into --out the files of #91's `measure_v7.py`: episodes.csv, shots.csv, gate.csv, meta.json.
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
_spec.loader.exec_module(m91)  # also loads #72's measure_aimers and puts scripts/ on sys.path
m72 = m91.m72

from _common import add_env_args, config_from_args  # noqa: E402

from flytracker import ENV_VERSION, load_opponent  # noqa: E402
from flytracker.env import FlyChaseEnv  # noqa: E402
from flytracker.players import ShotAimPlayer, baseline_player  # noqa: E402
from flytracker.wrappers import shot_tracker  # noqa: E402


class Noise:
    """A policy that returns a uniform random pair in [-1, 1]."""

    def __init__(self, seed: int):
        self.rng = np.random.default_rng(seed)

    def predict(self, obs, deterministic=True):
        return self.rng.uniform(-1.0, 1.0, size=2), None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base", help="run folder of the aimer that aims and fires (algo.fire = rule)")
    add_env_args(p)
    p.add_argument("--episodes", type=int, default=200)
    p.add_argument("--seed", type=int, default=20_000, help="episode i starts from seed + i")
    p.add_argument("--noise-scale", type=float, default=0.0)
    p.add_argument("--noise-seed", type=int, default=0)
    p.add_argument("--out", required=True)
    args = p.parse_args()

    cfg = config_from_args(args)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        base = load_opponent(args.base, "aimer", cfg)
    if base.fire != "rule":
        raise SystemExit("the base must leave firing to the rule")
    policy = Noise(args.noise_seed) if args.noise_scale > 0 else None
    player = ShotAimPlayer(policy, base.player, shot_tracker(cfg), scale=args.noise_scale)
    estimator = baseline_player(cfg).policy
    env = FlyChaseEnv(cfg)
    episodes, shots = [], []
    for i in range(args.episodes):
        ep, ep_shots = m72.run_episode(env, player, estimator, args.seed + i)
        ep.update(grazes=env.grazes, wall_shots=env.wall_shots)
        episodes.append(ep)
        shots.extend(ep_shots)
    gate = [{"id": e["seed"], "capture": e["captured"], "time": e["time_s"] if e["captured"] else cfg.max_seconds,
             "misfires": e["misfires"], "grazes": e["grazes"], "wall_shots": e["wall_shots"]} for e in episodes]
    out = Path(args.out)
    m72.write_csv(out / "episodes.csv", m91.EPISODE_COLUMNS, episodes)
    m72.write_csv(out / "shots.csv", m72.SHOT_COLUMNS, shots)
    m72.write_csv(out / "gate.csv", m91.GATE_COLUMNS, gate)
    model = Path(args.base) / "model.zip"
    meta = {
        "envVersion": ENV_VERSION,
        "argv": [a if not Path(a).is_dir() else Path(a).name for a in sys.argv[1:]],  # no local paths
        "seeds": [args.seed, args.seed + args.episodes - 1],
        "aimer": {"label": base.label + "+shot-rule", "fire": "rule", "noiseScale": args.noise_scale, "noiseSeed": args.noise_seed,
                  "baseSha256": hashlib.sha256(model.read_bytes()).hexdigest()},
        "env": cfg.to_dict(),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{base.label} shot-rule noise {args.noise_scale}: {m91.summary(gate)} -> {out.name}")


if __name__ == "__main__":
    main()
