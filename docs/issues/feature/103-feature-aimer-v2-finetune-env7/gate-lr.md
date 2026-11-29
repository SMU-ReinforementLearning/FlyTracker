# Gate — aimer v2 fine-tuned under version 7 with a smaller actor learning rate

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-29 (UTC), before any model of this gate was trained. Fifth gate of this issue (`gate.md`: no verdict; `gate-gamma.md`, `gate-mean.md`, `gate-noise.md`: all rejected).

Numbers known when this was written (version 7, rule fly, seeds 20000-20199, capture / time): aimer v2 0.843 / 4.851 s; `mean-ft-c` 0.407 / 7.757 s (`gate-mean.md`). From `diagnosis.md` Follow-up 3 (one run, seed 0, checkpoint every 1,000 steps, 10-20 episodes per number):

- Captures fall from 0.9 to 0.1 within the first 1,000 actor updates and stay at 0.0-0.2 for the next 21,000 steps.
- At step 101,000 the actor's action differs from v2's by 0.128 of the action range near the fly, 0.274 far, 0.620 with the fly out of view. Using the new actor only near the fly gives capture 0.05; only far 0.80; only out of view 0.85.
- The critic valued the move at +0.04 to +0.07.

A 1,600-step smoke run checked the mechanics of `--actor-lr` (saved actor learning rate 1e-5, critic 3e-4). No training run with it existed.

Ordered by the user on 2026-11-29 ("다음 실험은 ... 좋은 인스턴스 빌려서 진행해", after the proposal to lower the actor's learning rate). Threshold and exclusions are those of #101's Gate A.

## Hypothesis under test

Near the fly the critic has seen only v2's narrow actions, so its slope there is noise, and at the default learning rate the actor is carried out of the region where the aim holds before the critic can learn what leaving costs. If so, an actor that moves much more slowly keeps capturing while the critic catches up with the data the slightly changed actor produces.

## Questions

Three gates, each against aimer v2 on `time` without catching fewer flies: does the candidate catch the fly faster than aimer v2?

## Baseline

- Aimer v2 under version 7. Predictions file: #91's `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567`. Not regenerated.
- Truth file: `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv` — sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

All: exactly the `mean-ft-c` command of `gate-mean.md` plus `--actor-lr` (`--algo sac --eval-episodes 3 --device cpu --control accel --fire rule --critic-target mean --reward action_change=1.0 --steps 500000 --eval-every 25000 --init-from <v2 run of seed k> --init-warmup 50000 --init-critic-steps 50000 --seed <k>`), training seeds 0, 1, 2. The final model is used; no checkpoint is selected.

| name | actor learning rate | against the default 3e-4 |
| --- | --- | --- |
| `lr10-ft` | `--actor-lr 3e-5` | 1/10 |
| `lr30-ft` | `--actor-lr 1e-5` | 1/30 |
| `lr300-ft` | `--actor-lr 1e-6` | 1/300 |

- The control is `mean-ft-c` of `gate-mean.md` (actor learning rate 3e-4): same code path, lengths, seeds and source models. Not retrained.
- The three values are a coarse ladder chosen before training, not tuned on results. In the dense run the actor moved 0.13 near the fly in 1,000 steps; at 1/30 the same drift would take about 30,000 steps, at 1/300 most of the 400,000 actor-update steps.
- The critic's and the entropy coefficient's learning rates stay at 3e-4.
- Source models and their sha256 as in `gate-gamma.md` (`9836be4f…`, `e2f33b51…`, `804af38f…`).

## Metric

As in `gate-gamma.md`: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`; a condition's value per seed is the mean over its three models; `mae` against the truth, lower is better; target of every gate `time`. Reported, not gated: the other columns, each candidate against `mean-ft-c` on `time` and `capture`, each condition with the beam reaction off, training evaluations by step, and `diagnosis/departure.py` on each run (action change against v2 by band at 125,000 and at the end). Tools, versions and bootstrap settings as in `gate-gamma.md` (10,000 resamples, seed 42). Deterministic policies.

## Data

- Evaluation seeds 20000-20199, N = 200, rule fly, default `EnvConfig` of version 7. All must be present.
- Training evaluations use seeds from 10000.
- Neural fly (calibrated profile, stimulus off and on), seeds 20000-20059: reported, not gated.

## Threshold

- Each gate: adopt when P(candidate better than v2) >= `0.90` by paired bootstrap on `time`. Not relaxed for any gate.
- Three candidates are looked at once: a candidate that passes with P below 0.99 is reported as passing and flagged for a repeat with new training seeds before it is named aimer v3.

## Selection rule

None on the gate's seeds. If more than one gate passes, aimer v3 is the passing candidate with the lowest pooled `time`.

## Pre-declared exclusions / sensitivity checks

- Capture (every gate): P(candidate misses fewer flies than v2) < 0.10 on `capture` -> not adopted even if `time` passes.
- Per model (every gate): any of the three models with P(better than pooled v2) < 0.50 on `time` -> **undecided**.
- A missing seed or a condition with fewer than three final models is a failed run for that condition; the other conditions are still read.

## Reading for the diagnosis, declared now

Not a gate.

- **Survives the first actor updates**, per condition: the training evaluation at step 125,000 (the first after the actor updates begin; 0 of 3 in all 21 earlier fine-tuning runs) has at least 2 of 3 captures in at least two of the three runs.
- **Keeps capturing**, per condition, as in `gate-gamma.md`: at least two of three runs with at least 2 of 3 final-evaluation captures, and at least two of three runs with last-fifth training episode length below 400.
- The hypothesis is **supported** when `lr30-ft` or `lr10-ft` survives the first actor updates and keeps capturing, and its actor has moved (mean action change against v2 near the fly at the end at least 0.02 of the range, from `departure.py`).
- `lr300-ft` alone is not support: at 1/300 the actor may hardly move, and an unchanged v2 captures by construction. If only `lr300-ft` keeps capturing, the result is "a slower actor delays the loss", not "a slower actor learns".
- The hypothesis is **not supported** when `lr30-ft` and `lr300-ft` both fail to survive the first actor updates: the loss does not depend on how fast the actor moves.
- A candidate can keep capturing and still fail its gate (it is v2, not better than v2). That is a reject with the reading supported, and it would mean fine-tuning is stable but has nothing to gain at these settings.

## Verdict

Not measured yet.
