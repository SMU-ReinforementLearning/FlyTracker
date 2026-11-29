"""Issue #103 diagnosis: refit only the critic on data of a fixed policy, with different targets.

usage (from the repo root):
    python .../diagnosis/critic_refit.py collect --config <run> --model <zip> --steps 50000 --seed 0 --buffer <file.pkl>
    python .../diagnosis/critic_refit.py fit --config <run> --model <zip> --buffer <file.pkl> --target min|mean|own \
        --updates 50000 --label <name> --out <dir>

`collect` lets the loaded policy act (sampled actions, no update) in the training environment of `--config` and saves
the replay buffer. `fit` loads the same model and that buffer and updates only the critic, as SAC does (batch 256,
the model's optimizer, discount, entropy coefficient and tau), except for how the two target critics are combined:

- min:  the smaller of the two (SAC as it is; this repeats the critic-only phase of `--init-critic-steps`)
- mean: their mean
- own:  each critic bootstraps from its own target network

The actor is never touched. At a few points it prints the critic's value at the first step of the episodes with seeds
20000.. (the same start states `value_check.py` uses), read as min and as mean of the two critics, and the mean
absolute difference between the two critics there. Compare with the realised start return `g0_soft` of
`value_check.py` for the same model.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from stable_baselines3 import SAC  # noqa: E402
from stable_baselines3.common.monitor import Monitor  # noqa: E402
from stable_baselines3.common.utils import polyak_update  # noqa: E402

from flytracker import load_opponent, make_env  # noqa: E402
from flytracker.env import EnvConfig  # noqa: E402


class PolicyActs(SAC):
    def _sample_action(self, learning_starts, action_noise=None, n_envs=1):
        return super()._sample_action(0, action_noise, n_envs)


def build_env(config_dir: str):
    conf = json.loads((Path(config_dir) / "config.json").read_text(encoding="utf-8"))
    cfg = EnvConfig.from_dict(conf["env"])
    algo = conf["algo"]
    fly = load_opponent("rule", "fly", cfg)
    return make_env(cfg, "continuous", algo["frameStack"], fly=fly.player, assist=algo["assist"],
                    control=algo["control"], fire=algo["fire"], aim=None, fire_prior="none")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["collect", "fit"])
    p.add_argument("--config", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--buffer", required=True)
    p.add_argument("--steps", type=int, default=50000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--target", choices=["min", "mean", "own"], default="min")
    p.add_argument("--updates", type=int, default=50000)
    p.add_argument("--starts", type=int, default=30)
    p.add_argument("--label", default="fit")
    p.add_argument("--out", default=None)
    a = p.parse_args()

    env = Monitor(build_env(a.config))
    model = PolicyActs.load(a.model, env=env, device="cpu")
    model.set_random_seed(a.seed)

    if a.mode == "collect":
        model.learning_starts = a.steps + 1
        model.learn(total_timesteps=a.steps)
        model.save_replay_buffer(a.buffer)
        print(json.dumps({"collected": model.replay_buffer.size()}))
        return

    model.load_replay_buffer(a.buffer)
    alpha = float(torch.exp(model.log_ent_coef.detach()))
    # start states and the policy's first action, fixed for every readout
    torch.manual_seed(0)
    raw = build_env(a.config)
    obs0 = torch.as_tensor(np.stack([np.asarray(raw.reset(seed=20000 + i)[0], dtype=np.float32) for i in range(a.starts)]))
    with torch.no_grad():
        act0, _ = model.actor.action_log_prob(obs0)

    def readout(step: int) -> dict:
        with torch.no_grad():
            q = torch.cat(model.critic(obs0, act0), dim=1)
        r = {"label": a.label, "target": a.target, "updates": step, "q0_min": round(float(q.min(dim=1).values.mean()), 3),
             "q0_mean": round(float(q.mean()), 3), "gap": round(float((q[:, 0] - q[:, 1]).abs().mean()), 3)}
        print(json.dumps(r), flush=True)
        return r

    marks = sorted({0, a.updates // 4, a.updates // 2, a.updates})
    rows = [readout(0)]
    for step in range(1, a.updates + 1):
        d = model.replay_buffer.sample(256, env=model._vec_normalize_env)
        with torch.no_grad():
            next_a, next_logp = model.actor.action_log_prob(d.next_observations)
            nq = torch.cat(model.critic_target(d.next_observations, next_a), dim=1)
            if a.target == "min":
                nq = nq.min(dim=1, keepdim=True).values
            elif a.target == "mean":
                nq = nq.mean(dim=1, keepdim=True)
            target = d.rewards + (1 - d.dones) * model.gamma * (nq - alpha * next_logp.reshape(-1, 1))
        cur = model.critic(d.observations, d.actions)
        loss = 0.5 * sum(F.mse_loss(c, target[:, i:i + 1] if a.target == "own" else target) for i, c in enumerate(cur))
        model.critic.optimizer.zero_grad()
        loss.backward()
        model.critic.optimizer.step()
        polyak_update(model.critic.parameters(), model.critic_target.parameters(), model.tau)
        if step in marks:
            rows.append(readout(step))
    if a.out:
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        (out / f"{a.label}.json").write_text(json.dumps(rows), encoding="utf-8")


if __name__ == "__main__":
    main()
