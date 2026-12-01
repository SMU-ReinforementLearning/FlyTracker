"""Issue #108: how much a trained shot network changes the turn during shots (gate.md, reading "the correction is used").

usage (from the repo root):
  python docs/issues/feature/108-feature-shot-phase-aimer-net/shot_use.py <shot run> --out <json> [--episodes 200] [--seed 20000]

Plays the run as `load_opponent` builds it (v2 aims, the rule fires, the network corrects the rule tracker's turn during
the shot, deterministic) and records the network's output on every step where `shot_turn` applies it.
Writes: steps inside shots, mean absolute output (range 1) per axis and overall, mean signed output per axis,
the share of outputs at the bound (|x| > 0.99), and the capture rate of these episodes.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
_spec = importlib.util.spec_from_file_location("measure_v7", ROOT / "docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/measure_v7.py")
m91 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m91)
m72 = m91.m72

from _common import add_env_args, config_from_args  # noqa: E402

from flytracker import load_opponent, players  # noqa: E402
from flytracker.env import FlyChaseEnv  # noqa: E402
from flytracker.players import baseline_player  # noqa: E402
from flytracker.wrappers import OBS  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", help="run folder of a shot network (algo.shotBase set)")
    add_env_args(p)
    p.add_argument("--episodes", type=int, default=200)
    p.add_argument("--seed", type=int, default=20_000)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    cfg = config_from_args(args)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        opp = load_opponent(args.run, "aimer", cfg)
    if not isinstance(opp.player, players.ShotAimPlayer):
        raise SystemExit("not a shot network run")

    used: list[np.ndarray] = []
    inner = players.shot_turn

    def recording(obs, base_action, correction, tracker, scale, own=False):
        o = np.asarray(obs, dtype=float).reshape(-1)
        a = np.asarray(base_action, dtype=float).reshape(-1)
        if own:
            if o[OBS["visible"]][0] > 0.5:  # a takeover step: the output is the turn itself
                used.append(np.asarray(correction, dtype=float).reshape(-1)[:2].copy())
        elif scale > 0 and o[OBS["visible"]][0] > 0.5 and (o[OBS["shot"]][0] > 0.0 or a[2] > 0.0):  # the condition of wrappers.shot_turn
            used.append(np.asarray(correction, dtype=float).reshape(-1)[:2].copy())
        return inner(obs, base_action, correction, tracker, scale, own=own)

    players.shot_turn = recording
    estimator = baseline_player(cfg).policy
    env = FlyChaseEnv(cfg)
    caught = 0
    for i in range(args.episodes):
        ep, _ = m72.run_episode(env, opp.player, estimator, args.seed + i)
        caught += int(ep["captured"])
    u = np.array(used) if used else np.zeros((0, 2))
    res = {
        "run": Path(args.run).parent.name,
        "scale": opp.player.scale,
        "episodes": args.episodes,
        "seeds": [args.seed, args.seed + args.episodes - 1],
        "capture": caught / args.episodes,
        "shot_steps": int(len(u)),
        "mean_abs": float(np.abs(u).mean()) if len(u) else None,
        "mean_abs_yaw_pitch": np.abs(u).mean(axis=0).round(4).tolist() if len(u) else None,
        "mean_signed_yaw_pitch": u.mean(axis=0).round(4).tolist() if len(u) else None,
        "share_at_bound": float((np.abs(u) > 0.99).mean()) if len(u) else None,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
