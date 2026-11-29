"""Issue #103 diagnosis, no training: which part of a changed actor loses the captures?

usage (from the repo root):
    python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/hybrid.py \
        --run <run folder> --ref-step 100000 --step 101000 [--episodes 20] [--seed 20000]

Rolls out, without sampling noise, policies that take the action of the checkpoint `--step` in some distance bands
and the action of the reference checkpoint in the others (`near`: fly in view and beam within 5 mm, `far`: in view
and farther, `lost`: not in view). Prints capture rate and mean episode length for each mix.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from stable_baselines3 import SAC  # noqa: E402

from flytracker import load_opponent, make_env  # noqa: E402
from flytracker.env import EnvConfig  # noqa: E402

BANDS = ["near", "far", "lost"]
MIXES = [(), ("near",), ("far",), ("lost",), ("near", "far"), ("near", "far", "lost")]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", required=True)
    p.add_argument("--ref-step", type=int, required=True)
    p.add_argument("--step", type=int, required=True)
    p.add_argument("--episodes", type=int, default=20)
    p.add_argument("--seed", type=int, default=20000)
    a = p.parse_args()

    run = Path(a.run)
    conf = json.loads((run / "config.json").read_text(encoding="utf-8"))
    cfg = EnvConfig.from_dict(conf["env"])
    algo = conf["algo"]
    fly = load_opponent("rule", "fly", cfg)
    env = make_env(cfg, "continuous", algo["frameStack"], fly=fly.player, assist=algo["assist"],
                   control=algo["control"], fire=algo["fire"], aim=None, fire_prior="none")
    ref = SAC.load(run / "checkpoints" / f"step_{a.ref_step:07d}.zip", device="cpu")
    new = SAC.load(run / "checkpoints" / f"step_{a.step:07d}.zip", device="cpu")

    for mix in MIXES:
        caps, lens = [], []
        for i in range(a.episodes):
            obs, info = env.reset(seed=a.seed + i)
            terminated = truncated = False
            n = 0
            while not (terminated or truncated):
                band = "lost" if not info.get("visible") else ("near" if info["beam_dist"] <= 0.005 else "far")
                act, _ = (new if band in mix else ref).predict(obs, deterministic=True)
                obs, _, terminated, truncated, info = env.step(act)
                n += 1
            caps.append(int(terminated)); lens.append(n)
        print(json.dumps({"step": a.step, "new_actor_in": list(mix) or ["none"], "capture": round(float(np.mean(caps)), 3),
                          "steps": round(float(np.mean(lens)), 1)}), flush=True)


if __name__ == "__main__":
    main()
