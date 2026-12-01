"""Issue #103 diagnosis: what changes in the first actor updates of a fine-tuning run?

usage (from the repo root):
    python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/departure.py \
        --run <run folder with config.json and checkpoints/> --ref-step 100000 --steps 100000,101000,... \
        [--ref-episodes 20] [--episodes 10] [--seed 20000] --out <file.json>

The checkpoint at `--ref-step` is the reference: its actor is still the starting aimer (the actor is frozen until then).
The reference is rolled out without sampling noise; every state it visits is kept with its distance band
(`near`: fly in view and beam within 5 mm, `far`: in view and farther, `lost`: not in view), the reference action,
and the discounted return the reference really got from that state (states whose return is cut by the time limit
within 200 steps are left out of the return comparison).

For each checkpoint, on those same states:
- `d_act`: mean absolute difference between its action and the reference action, per band,
- `std`: its action standard deviation (before the tanh), per band,
- `q_ref_err`: its critic's value of the reference action minus the return the reference really got, per band,
- `q_gain`: its critic's value of its own action minus its value of the reference action, per band
  (what the critic promises the actor for having moved),
and from its own rollout without sampling noise: capture rate, the discounted return from the first step (`g0`),
and the critic's value of the first state and action (`q0`).
"""

from __future__ import annotations

import argparse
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


def rollout(env, model, episodes: int, seed: int, gamma: float, keep: bool):
    """Deterministic rollout. Returns capture rate, mean g0, mean q0, and (if keep) states, bands, return-to-go, mask."""
    caps, g0s, q0s = [], [], []
    S, B, G, M = [], [], [], []
    for i in range(episodes):
        obs, info = env.reset(seed=seed + i)
        rs, ss, bs = [], [], []
        terminated = truncated = False
        first = True
        while not (terminated or truncated):
            act, _ = model.predict(obs, deterministic=True)
            if first:
                with torch.no_grad():
                    o = torch.as_tensor(np.asarray(obs, dtype=np.float32)).unsqueeze(0)
                    a = model.actor(o, deterministic=True)
                    q0s.append(float(torch.cat(model.critic(o, a), dim=1).mean()))
                first = False
            ss.append(np.asarray(obs, dtype=np.float32)); bs.append(band_of(info))
            obs, r, terminated, truncated, info = env.step(act)
            rs.append(r)
        n = len(rs)
        g = np.zeros(n); acc = 0.0
        for t in range(n - 1, -1, -1):
            acc = rs[t] + gamma * acc
            g[t] = acc
        caps.append(int(terminated)); g0s.append(g[0])
        if keep:
            S += ss; B += bs; G += list(g)
            M += [True] * n if terminated else [t < n - 200 for t in range(n)]
    out = {"capture": round(float(np.mean(caps)), 3), "g0": round(float(np.mean(g0s)), 3), "q0": round(float(np.mean(q0s)), 3)}
    if keep:
        return out, np.array(S), np.array(B), np.array(G), np.array(M)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", required=True)
    p.add_argument("--ref-step", type=int, required=True)
    p.add_argument("--steps", required=True, help="comma-separated checkpoint steps")
    p.add_argument("--ref-episodes", type=int, default=20)
    p.add_argument("--episodes", type=int, default=10)
    p.add_argument("--seed", type=int, default=20000)
    p.add_argument("--out", required=True)
    a = p.parse_args()

    run = Path(a.run)
    conf = json.loads((run / "config.json").read_text(encoding="utf-8"))
    cfg = EnvConfig.from_dict(conf["env"])
    algo = conf["algo"]
    fly = load_opponent("rule", "fly", cfg)
    env = make_env(cfg, "continuous", algo["frameStack"], fly=fly.player, assist=algo["assist"],
                   control=algo["control"], fire=algo["fire"], aim=None, fire_prior="none")

    def load(step: int):
        return SAC.load(run / "checkpoints" / f"step_{step:07d}.zip", device="cpu")

    ref = load(a.ref_step)
    gamma = float(algo.get("gamma", ref.gamma))
    ref_roll, S, B, G, M = rollout(env, ref, a.ref_episodes, a.seed, gamma, keep=True)
    St = torch.as_tensor(S)
    with torch.no_grad():
        A_ref = ref.actor(St, deterministic=True)
    print(json.dumps({"reference": a.ref_step, **ref_roll, "states": int(len(S)),
                      "band_share": {BANDS[j]: round(float((B == j).mean()), 3) for j in range(3)}}), flush=True)

    rows = []
    for step in [int(x) for x in a.steps.split(",")]:
        m = load(step)
        with torch.no_grad():
            A = m.actor(St, deterministic=True)
            std = m.actor.get_action_dist_params(St)[1].exp().mean(dim=1).numpy()
            q_ref = torch.cat(m.critic(St, A_ref), dim=1).mean(dim=1).numpy()
            q_own = torch.cat(m.critic(St, A), dim=1).mean(dim=1).numpy()
        d = (A - A_ref).abs().mean(dim=1).numpy()
        row = {"step": step, "ent_coef": round(float(m.log_ent_coef.detach().exp()), 5) if getattr(m, "log_ent_coef", None) is not None else None}
        for name, v, mask in [("d_act", d, None), ("std", std, None), ("q_ref_err", q_ref - G, M), ("q_gain", q_own - q_ref, None)]:
            row[name] = {BANDS[j]: round(float(v[(B == j) & (mask if mask is not None else True)].mean()), 4) for j in range(3)}
        row.update(rollout(env, m, a.episodes, a.seed, gamma, keep=False))
        rows.append(row)
        print(json.dumps(row), flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"reference": ref_roll, "rows": rows}), encoding="utf-8")


if __name__ == "__main__":
    main()
