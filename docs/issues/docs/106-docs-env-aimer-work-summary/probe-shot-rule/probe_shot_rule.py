"""Exploratory probe (not a gate): aimer v2, with the turn action replaced by the rule tracker while a shot is on.

Run from the worktree root:
  env -u VIRTUAL_ENV -u PYTHONPATH uv run --extra train python <this file> <out dir> <v2 run dir> [<v2 run dir> ...]
"""
import csv
import random
import sys
import warnings
from pathlib import Path

import numpy as np

from flytracker import ENV_VERSION, load_opponent
from flytracker.env import OBS, EnvConfig, FlyChaseEnv
from flytracker.players import baseline_player

SEED0, N = 20_000, 200


class ShotRule:
    """v2 aims and the rule fires as usual; from the step that fires until the shot ends, the rule tracker turns."""

    def __init__(self, v2, rule):
        self.v2, self.rule = v2, rule
        self.swapped = 0

    def reset(self):
        self.v2.reset()
        self.rule.reset()

    def act(self, obs):
        a = np.asarray(self.v2.act(obs), dtype=float)
        visible = obs[OBS["visible"]][0] > 0.5
        in_shot = obs[OBS["shot"]][0] > 0.0 or a[2] > 0.0
        if in_shot and visible:
            a[:2] = np.asarray(self.rule.track(np.asarray(obs, dtype=np.float32)), dtype=float)[:2]
            self.swapped += 1
        return a


def run(env, player, seed, max_seconds):
    player.reset()
    obs, info = env.reset(seed=seed)
    done = False
    while not done:
        obs, _, term, trunc, info = env.step(player.act(obs))
        done = term or trunc
    cap = int(info["captured"])
    return {"id": seed, "capture": cap, "time": float(info["t"]) if cap else max_seconds,
            "shots": info["shots"], "grazes": env.grazes, "wall_shots": env.wall_shots}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    cfg = EnvConfig()
    assert ENV_VERSION == 7, ENV_VERSION
    rows = {"v2": [], "v2+shot-rule": []}
    for run_dir in sys.argv[2:]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            v2 = load_opponent(run_dir, "aimer", cfg).player
        hybrid = ShotRule(v2, baseline_player(cfg).policy)
        env = FlyChaseEnv(cfg)
        for name, player in (("v2", v2), ("v2+shot-rule", hybrid)):
            for i in range(N):
                r = run(env, player, SEED0 + i, cfg.max_seconds)
                r["model"] = Path(run_dir).name
                rows[name].append(r)
            part = rows[name][-N:]
            print(f"{Path(run_dir).name} {name}: capture {sum(x['capture'] for x in part)}/{N} "
                  f"time {sum(x['time'] for x in part) / N:.3f}s", flush=True)
    for name, rs in rows.items():
        with open(out / f"{name}.csv", "w", newline="\n", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["model", "id", "capture", "time", "shots", "grazes", "wall_shots"])
            w.writeheader()
            w.writerows(rs)

    def pooled(rs):
        n = len(rs)
        return (sum(r["capture"] for r in rs), n, sum(r["time"] for r in rs) / n, sum(r["shots"] for r in rs) / n,
                sum(r["grazes"] for r in rs) / n, sum(r["wall_shots"] for r in rs) / n)

    for name, rs in rows.items():
        c, n, t, s, g, wl = pooled(rs)
        print(f"{name}: capture {c}/{n} ({c / n:.3f}) time {t:.3f}s shots/ep {s:.2f} grazes/ep {g:.3f} wall/ep {wl:.3f}")

    # paired bootstrap over the 200 seeds; a seed's value is the mean over the models
    def per_seed(rs, key):
        d = {}
        for r in rs:
            d.setdefault(r["id"], []).append(r[key])
        return [sum(v) / len(v) for _, v in sorted(d.items())]

    rng = random.Random(42)
    for key, better in (("time", "lower"), ("capture", "higher")):
        a, b = per_seed(rows["v2"], key), per_seed(rows["v2+shot-rule"], key)
        wins = ties = 0
        diffs = []
        for _ in range(10_000):
            idx = [rng.randrange(N) for _ in range(N)]
            d = sum(b[i] - a[i] for i in idx) / N
            diffs.append(d)
            good = d < 0 if better == "lower" else d > 0
            wins += good
            ties += d == 0
        diffs.sort()
        print(f"{key}: delta {sum(b) / N - sum(a) / N:+.4f} 95% CI [{diffs[249]:+.4f}, {diffs[9749]:+.4f}] "
              f"P(hybrid better) {(wins + ties / 2) / 10_000:.3f}")


if __name__ == "__main__":
    main()
