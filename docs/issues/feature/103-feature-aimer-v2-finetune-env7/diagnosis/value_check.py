"""Issue #103 diagnosis, no training: is the critic right about the policy it is trained with?

usage (from the repo root):
    python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/value_check.py \
        --config <run folder with config.json> --model <label>=<model .zip> [--next <model .zip>] \
        [--episodes 200] [--seed 20000] --out <dir>

Rolls the model out in the training environment of `--config` (rule fly, the fire rule, actions sampled as in SAC
training) and compares, step by step, the critic's value Q(s, a) with the return that actually followed.

Printed per model:
- capture rate, undiscounted episode return (what TensorBoard's `ep_rew_mean` shows),
- G0: the discounted return from the first step of the episode, plain and with SAC's entropy term. The start states
  are the same for every model (same seeds), so G0 compares policies under the objective SAC optimises.
- Q against the realised soft return on the steps where the return is known (see `usable`): bias, mean absolute
  error, correlation.
- with `--next`: at the states this model visits, the value this model's critic gives to the actions of the next
  model, minus the value it gives to its own actions (the improvement the critic promises for that policy change).

The realised soft return follows SB3's target: G_t = r_t + gamma * (G_{t+1} - alpha * log pi(a_{t+1}|s_{t+1})), and
G_T = r_T at a capture. An episode cut by the time limit has no known tail (training bootstraps there), so its last
`--tail` steps are left out of the comparison with Q; gamma^300 is 0.05.
"""

from __future__ import annotations

import argparse
import csv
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


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", required=True)
    p.add_argument("--model", required=True, help="<label>=<zip>")
    p.add_argument("--next", default=None)
    p.add_argument("--episodes", type=int, default=200)
    p.add_argument("--seed", type=int, default=20000)
    p.add_argument("--tail", type=int, default=300)
    p.add_argument("--out", required=True)
    a = p.parse_args()

    conf = json.loads((Path(a.config) / "config.json").read_text(encoding="utf-8"))
    cfg = EnvConfig.from_dict(conf["env"])
    algo = conf["algo"]
    fly = load_opponent("rule", "fly", cfg)
    env = make_env(cfg, "continuous", algo["frameStack"], fly=fly.player, assist=algo["assist"],
                   control=algo["control"], fire=algo["fire"], aim=None, fire_prior="none")
    label, zip_path = a.model.split("=", 1)
    model = SAC.load(zip_path, device="cpu")
    nxt = SAC.load(a.next, device="cpu") if a.next else None
    gamma = float(algo.get("gamma", model.gamma))
    alpha = float(torch.exp(model.log_ent_coef.detach())) if model.log_ent_coef is not None else float(model.ent_coef)
    torch.manual_seed(0)

    def q_of(obs_t, act_t) -> float:
        return float(torch.min(torch.cat(model.critic(obs_t, act_t), dim=1)))

    rows, q_all, g_all, promise, promise_soft, stds = [], [], [], [], [], []
    for i in range(a.episodes):
        obs, _ = env.reset(seed=a.seed + i)
        rew, qs, logps = [], [], []
        terminated = truncated = False
        while not (terminated or truncated):
            obs_t = torch.as_tensor(np.asarray(obs, dtype=np.float32)).unsqueeze(0)
            with torch.no_grad():
                act_t, logp = model.actor.action_log_prob(obs_t)
                q = q_of(obs_t, act_t)
                stds.append(float(model.actor.get_action_dist_params(obs_t)[1].exp().mean()))
                if nxt is not None:
                    act_n, logp_n = nxt.actor.action_log_prob(obs_t)
                    dq = q_of(obs_t, act_n) - q
                    promise.append(dq)
                    promise_soft.append(dq - alpha * (float(logp_n) - float(logp)))
            obs, r, terminated, truncated, _ = env.step(model.policy.unscale_action(act_t.numpy()[0]))
            rew.append(float(r)); qs.append(q); logps.append(float(logp))
        n = len(rew)
        g_plain = np.zeros(n); g_soft = np.zeros(n)
        g_plain[-1] = g_soft[-1] = rew[-1]
        for t in range(n - 2, -1, -1):
            g_plain[t] = rew[t] + gamma * g_plain[t + 1]
            g_soft[t] = rew[t] + gamma * (g_soft[t + 1] - alpha * logps[t + 1])
        usable = n if terminated else max(0, n - a.tail)
        q_all.extend(qs[:usable]); g_all.extend(g_soft[:usable])
        rows.append({"seed": a.seed + i, "captured": int(terminated), "steps": n, "return": sum(rew),
                     "g0": g_plain[0], "g0_soft": g_soft[0], "q0": qs[0]})

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{label}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    q, g = np.array(q_all), np.array(g_all)
    m = lambda k: float(np.mean([r[k] for r in rows]))  # noqa: E731
    s = {"label": label, "episodes": len(rows), "gamma": gamma, "alpha": round(alpha, 5), "action_std": round(float(np.mean(stds)), 4),
         "capture": round(m("captured"), 3), "return": round(m("return"), 2), "g0": round(m("g0"), 3),
         "g0_soft": round(m("g0_soft"), 3), "q0": round(m("q0"), 3), "usable_steps": int(q.size),
         "q_mean": round(float(q.mean()), 3), "g_mean": round(float(g.mean()), 3), "bias": round(float((q - g).mean()), 3),
         "mae": round(float(np.abs(q - g).mean()), 3), "corr": round(float(np.corrcoef(q, g)[0, 1]), 3)}
    if promise:
        s["promised_dq"] = round(float(np.mean(promise)), 4)
        s["promised_soft"] = round(float(np.mean(promise_soft)), 4)
    (out / f"{label}.json").write_text(json.dumps(s), encoding="utf-8")
    print(json.dumps(s))


if __name__ == "__main__":
    main()
