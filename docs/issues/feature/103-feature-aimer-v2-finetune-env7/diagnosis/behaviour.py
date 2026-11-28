"""Issue #103 diagnosis, no training: what does a policy do under version 7, and what does the reward pay for it?

usage (from the repo root):
    python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/behaviour.py \
        --config <run folder with config.json> --model <label>=<model .zip> \
        [--episodes 60] [--seed 20000] [--deterministic] [--no-fire] --out <dir>

Rolls the model out in the training environment of `--config` (rule fly, the fire rule) and prints:
- capture rate, shots and grazes per episode, share of steps the fly is alarmed,
- share of steps by distance between beam and fly (bands in mm; `lost` = fly not in view),
- the return split by reward term, undiscounted and discounted from the first step (G0, gamma of the run),
- the policy's action standard deviation (before the tanh) with the beam within 5 mm of the fly, and elsewhere,
- per-step reward (capture bonus left out) in the `--window` steps before a grazing shot began and after it ended.

`--no-fire` switches the fire rule off: the model aims exactly as before but no shot is ever fired, so the fly is
never startled by the beam and never captured. Comparing G0 with and without it says whether shooting pays under
the objective SAC optimises.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

from stable_baselines3 import SAC  # noqa: E402

from flytracker import load_opponent, make_env  # noqa: E402
from flytracker.env import EnvConfig  # noqa: E402
from flytracker.wrappers import RuleFire  # noqa: E402

BANDS = [1.25, 2.5, 5.0, 20.0]  # mm
TERMS = ["time", "beam", "lost", "action", "capture"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", required=True)
    p.add_argument("--model", required=True, help="<label>=<zip>")
    p.add_argument("--episodes", type=int, default=60)
    p.add_argument("--seed", type=int, default=20000)
    p.add_argument("--deterministic", action="store_true")
    p.add_argument("--no-fire", action="store_true")
    p.add_argument("--window", type=int, default=25)
    p.add_argument("--out", required=True)
    a = p.parse_args()

    conf = json.loads((Path(a.config) / "config.json").read_text(encoding="utf-8"))
    cfg = EnvConfig.from_dict(conf["env"])
    algo = conf["algo"]
    fly = load_opponent("rule", "fly", cfg)
    env = make_env(cfg, "continuous", algo["frameStack"], fly=fly.player, assist=algo["assist"],
                   control=algo["control"], fire=algo["fire"], aim=None, fire_prior="none")
    if a.no_fire:
        w = env
        while not isinstance(w, RuleFire):
            w = w.env
        w.tracker.wants_fire = lambda obs: False
    label, zip_path = a.model.split("=", 1)
    model = SAC.load(zip_path, device="cpu")
    gamma = float(algo.get("gamma", model.gamma))
    rw = cfg.reward
    torch.manual_seed(0)

    def beam_term(dist: float) -> float:
        return rw.beam * min(math.log1p(dist / cfg.capture_radius) / math.log1p(rw.beam_far / cfg.capture_radius), 1.0)

    band_steps = np.zeros(len(BANDS) + 2)
    plain = {k: [] for k in TERMS}
    disc = {k: [] for k in TERMS}
    captured, steps, shots, grazes, alarmed = [], [], [], [], 0
    before, after = [], []
    std_near, std_far = [], []  # action std (mean of the two turn values) with the beam within 5 mm of the fly, and elsewhere
    for i in range(a.episodes):
        obs, _ = env.reset(seed=a.seed + i)
        terms = {k: [] for k in TERMS}
        shaped, firing, graze_at = [], [], []
        g_prev = 0
        terminated = truncated = False
        info = {}
        while not (terminated or truncated):
            act, _ = model.predict(obs, deterministic=a.deterministic)
            with torch.no_grad():
                obs_t = torch.as_tensor(np.asarray(obs, dtype=np.float32)).unsqueeze(0)
                std = float(model.actor.get_action_dist_params(obs_t)[1].exp().mean())
            (std_near if info.get("visible") and info["beam_dist"] <= 0.005 else std_far).append(std)
            obs, r, terminated, truncated, info = env.step(act)
            t_beam = -beam_term(info["beam_dist"]) if info["visible"] else 0.0
            t_lost = 0.0 if info["visible"] else -rw.lost
            t_cap = rw.capture if terminated else 0.0
            t_act = r - (-rw.time) - t_beam - t_lost - t_cap
            for k, v in zip(TERMS, [-rw.time, t_beam, t_lost, t_act, t_cap]):
                terms[k].append(v)
            shaped.append(r - t_cap)
            firing.append(bool(info["firing"]))
            if info["grazes"] > g_prev:
                graze_at.append(len(shaped) - 1)
            g_prev = info["grazes"]
            alarmed += bool(info["fly_alarmed"])
            mm = info["beam_dist"] * 1000
            band_steps[len(BANDS) + 1 if not info["visible"] else int(np.searchsorted(BANDS, mm))] += 1
        n = len(shaped)
        w_disc = gamma ** np.arange(n)
        for k in TERMS:
            v = np.array(terms[k])
            plain[k].append(v.sum()); disc[k].append(float((v * w_disc).sum()))
        captured.append(int(terminated)); steps.append(n); shots.append(info["shots"]); grazes.append(info["grazes"])
        shaped = np.array(shaped)
        for t in graze_at:
            start = t
            while start > 0 and firing[start - 1]:
                start -= 1
            if start - a.window >= 0 and t + 1 + a.window <= n:
                before.append(shaped[start - a.window:start].mean())
                after.append(shaped[t + 1:t + 1 + a.window].mean())

    total = band_steps.sum()
    names = [f"<{BANDS[0]}"] + [f"{BANDS[j]}-{BANDS[j + 1]}" for j in range(len(BANDS) - 1)] + [f">{BANDS[-1]}", "lost"]
    s = {"label": label, "episodes": a.episodes, "deterministic": a.deterministic, "no_fire": a.no_fire, "gamma": gamma,
         "capture": round(float(np.mean(captured)), 3), "steps": round(float(np.mean(steps)), 1),
         "shots": round(float(np.mean(shots)), 2), "grazes": round(float(np.mean(grazes)), 2),
         "alarmed_share": round(alarmed / total, 3),
         "band_share_mm": {k: round(float(v / total), 3) for k, v in zip(names, band_steps)},
         "return": round(float(sum(np.mean(plain[k]) for k in TERMS)), 2),
         "return_terms": {k: round(float(np.mean(plain[k])), 2) for k in TERMS},
         "g0": round(float(sum(np.mean(disc[k]) for k in TERMS)), 3),
         "g0_terms": {k: round(float(np.mean(disc[k])), 3) for k in TERMS},
         "action_std_near": round(float(np.mean(std_near)), 4) if std_near else None,
         "action_std_far": round(float(np.mean(std_far)), 4) if std_far else None,
         "graze_windows": len(before),
         "reward_per_step_before_graze": round(float(np.mean(before)), 4) if before else None,
         "reward_per_step_after_graze": round(float(np.mean(after)), 4) if after else None}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tag = label + ("-det" if a.deterministic else "") + ("-nofire" if a.no_fire else "")
    (out / f"{tag}.json").write_text(json.dumps(s), encoding="utf-8")
    print(json.dumps(s))


if __name__ == "__main__":
    main()
