"""Issue #103 diagnosis: does the critic's promise for the moved actor match what the moved actions really earn?

usage (from the repo root):
    python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/advantage.py \
        --run <run folder with config.json and checkpoints/> --ref-step 100000 --new-step 125000 \
        [--episodes 20] [--every 7] [--horizons 1,5,25] [--cap 300] [--seed 20000] --out <file.json>

The checkpoint at `--ref-step` is the reference (its actor is still the starting aimer). It is rolled out without
sampling noise; every `--every`-th state is a branch point. At a branch point the environment is copied and played
without sampling noise, at most `--cap` steps:
- reference branch: the reference actor throughout,
- for each h in `--horizons`: the actor of `--new-step` for h steps, then the reference actor,
- for each h, the mirror branch: for h steps the action `2 * a_ref - a_new` (the same size of change in the opposite
  direction, clipped to the action range), then the reference actor. The reference rollouts mostly capture, so any
  change can lose; the mirror shows how much of the loss is that, and how much is the direction the actor took.
`real_gain[h]` is the discounted return of the h branch minus that of the reference branch (same fly, same random
state, so the difference comes from the h actions alone).

`promise` is what a critic says about the first action: Q(s, a_new) - Q(s, a_ref), mean of the two critics, for the
critic of the reference checkpoint (`promise_ref`) and of the new checkpoint (`promise_new`).

Per band (`near`: fly in view and beam within 5 mm, `far`: in view and farther, `lost`: not in view) the output has
means, the share of branch points with a negative real gain, the share with a positive promise, the share where the
promise is positive and the real gain negative, the rank correlation of promise and real gain at h = 1, and the
share of branches that end in a capture.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from stable_baselines3 import SAC  # noqa: E402

from flytracker import load_opponent, make_env  # noqa: E402
from flytracker.env import EnvConfig  # noqa: E402

BANDS = ["near", "far", "lost"]


def band_of(info: dict) -> int:
    if not info.get("visible"):
        return 2
    return 0 if info["beam_dist"] <= 0.005 else 1


def play(env, obs, first, h: int, then, gamma: float, cap: int, mirror: bool = False):
    """Play `first` for h steps, then `then`, on `env` from `obs`. Returns (discounted return, captured).

    With `mirror`, the first h actions are `2 * then - first`, clipped to the action range.
    """
    g, w = 0.0, 1.0
    for i in range(cap):
        act, _ = (first if i < h else then).predict(obs, deterministic=True)
        if mirror and i < h:
            base, _ = then.predict(obs, deterministic=True)
            act = np.clip(2 * base - act, env.action_space.low, env.action_space.high)
        obs, r, terminated, truncated, _ = env.step(act)
        g += w * r
        w *= gamma
        if terminated or truncated:
            return g, bool(terminated)
    return g, False


def spearman(x: np.ndarray, y: np.ndarray) -> float | None:
    if len(x) < 3 or np.all(x == x[0]) or np.all(y == y[0]):
        return None
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
    return round(float(np.corrcoef(rx, ry)[0, 1]), 3)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", required=True)
    p.add_argument("--ref-step", type=int, required=True)
    p.add_argument("--new-step", type=int, required=True)
    p.add_argument("--episodes", type=int, default=20)
    p.add_argument("--every", type=int, default=7)
    p.add_argument("--horizons", default="1,5,25")
    p.add_argument("--cap", type=int, default=300)
    p.add_argument("--seed", type=int, default=20000)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    hs = [int(x) for x in a.horizons.split(",")]

    run = Path(a.run)
    conf = json.loads((run / "config.json").read_text(encoding="utf-8"))
    cfg = EnvConfig.from_dict(conf["env"])
    algo = conf["algo"]
    fly = load_opponent("rule", "fly", cfg)
    env = make_env(cfg, "continuous", algo["frameStack"], fly=fly.player, assist=algo["assist"],
                   control=algo["control"], fire=algo["fire"], aim=None, fire_prior="none")
    ref = SAC.load(run / "checkpoints" / f"step_{a.ref_step:07d}.zip", device="cpu")
    new = SAC.load(run / "checkpoints" / f"step_{a.new_step:07d}.zip", device="cpu")
    gamma = float(algo.get("gamma", ref.gamma))

    S, B, G_ref, C_ref = [], [], [], []
    G_h = {h: [] for h in hs}
    C_h = {h: [] for h in hs}
    G_m = {h: [] for h in hs}
    C_m = {h: [] for h in hs}
    checked = 0
    for e in range(a.episodes):
        obs, info = env.reset(seed=a.seed + e)
        t = 0
        terminated = truncated = False
        while not (terminated or truncated):
            if t % a.every == 0:
                g0, c0 = play(copy.deepcopy(env), obs, ref, 0, ref, gamma, a.cap)
                if checked < 5:  # the copy must replay exactly
                    g1, _ = play(copy.deepcopy(env), obs, ref, 0, ref, gamma, a.cap)
                    assert g0 == g1, f"copied environments diverge: {g0} != {g1}"
                    checked += 1
                S.append(np.asarray(obs, dtype=np.float32)); B.append(band_of(info)); G_ref.append(g0); C_ref.append(c0)
                for h in hs:
                    g, c = play(copy.deepcopy(env), obs, new, h, ref, gamma, a.cap)
                    G_h[h].append(g); C_h[h].append(c)
                    g, c = play(copy.deepcopy(env), obs, new, h, ref, gamma, a.cap, mirror=True)
                    G_m[h].append(g); C_m[h].append(c)
            act, _ = ref.predict(obs, deterministic=True)
            obs, _, terminated, truncated, info = env.step(act)
            t += 1
        print(json.dumps({"episode": e, "steps": t, "captured": bool(terminated), "points": len(S)}), flush=True)

    St = torch.as_tensor(np.array(S))
    B = np.array(B); G_ref = np.array(G_ref); C_ref = np.array(C_ref)
    with torch.no_grad():
        A_ref = ref.actor(St, deterministic=True)
        A_new = new.actor(St, deterministic=True)
        prom = {}
        for name, m in [("promise_ref", ref), ("promise_new", new)]:
            prom[name] = (torch.cat(m.critic(St, A_new), dim=1).mean(dim=1) - torch.cat(m.critic(St, A_ref), dim=1).mean(dim=1)).numpy()
    d_act = (A_new - A_ref).abs().mean(dim=1).numpy()

    out = {"run": str(run), "ref_step": a.ref_step, "new_step": a.new_step, "gamma": gamma, "points": int(len(S)), "bands": {}}
    for j, bn in enumerate(BANDS):
        k = B == j
        row = {"n": int(k.sum())}
        if k.sum():
            row["d_act"] = round(float(d_act[k].mean()), 4)
            row["capture_ref"] = round(float(C_ref[k].mean()), 3)
            for name, v in prom.items():
                row[name] = {"mean": round(float(v[k].mean()), 4), "share_pos": round(float((v[k] > 0).mean()), 3)}
            for h in hs:
                d = np.array(G_h[h])[k] - G_ref[k]
                row[f"real_gain_h{h}"] = {"mean": round(float(d.mean()), 4), "median": round(float(np.median(d)), 4),
                                          "share_neg": round(float((d < 0).mean()), 3), "share_pos": round(float((d > 0).mean()), 3),
                                          "capture": round(float(np.array(C_h[h])[k].mean()), 3)}
                for name, v in prom.items():
                    row[f"real_gain_h{h}"][f"{name}_pos_real_neg"] = round(float(((v[k] > 0) & (d < 0)).mean()), 3)
                    row[f"real_gain_h{h}"][f"{name}_rank_corr"] = spearman(v[k], d)
                dm = np.array(G_m[h])[k] - G_ref[k]
                row[f"mirror_gain_h{h}"] = {"mean": round(float(dm.mean()), 4), "median": round(float(np.median(dm)), 4),
                                            "share_neg": round(float((dm < 0).mean()), 3), "capture": round(float(np.array(C_m[h])[k].mean()), 3),
                                            "new_better_than_mirror": round(float((d > dm).mean()), 3)}
        out["bands"][bn] = row
        print(json.dumps({bn: row}), flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
