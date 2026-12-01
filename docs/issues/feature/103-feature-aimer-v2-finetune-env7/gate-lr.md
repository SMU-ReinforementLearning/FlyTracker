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

Measured 2026-11-29 (UTC) on a rented instance (Ryzen 9 9950X, commit `6ac59b8`, nine runs in parallel, 500,000 steps each). All nine runs finished; 9 models, 36 measurement outputs, hashes checked after download. Pooled files in `gate-lr/`, per-model files in `gate-lr/models/`.

**All three gates: reject.** P(better than v2) on `time` is 0.000 for every candidate and every single model, and 0.000 on `capture`. Aimer v2 stays.

| candidate | capture | time (s) | P(better than v2), time | P, capture | vs `mean-ft-c`: time | vs `mean-ft-c`: capture |
| --- | --- | --- | --- | --- | --- | --- |
| aimer v2 | 0.843 | 4.851 | | | | |
| `mean-ft-c` (control, 3e-4) | 0.407 | 7.757 | | | | |
| `lr10-ft` (3e-5) | 0.543 | 7.099 | 0.000 | 0.000 | −0.658, P 1.000 | +0.137, P 1.000 |
| `lr30-ft` (1e-5) | 0.273 | 8.600 | 0.000 | 0.000 | +0.843, P 0.000 | −0.133, P 0.000 |
| `lr300-ft` (1e-6) | 0.472 | 7.367 | 0.000 | 0.000 | −0.389, P 0.996 | +0.065, P 0.997 |

95% CI of the `time` difference against v2: `lr10-ft` [+1.96, +2.53], `lr30-ft` [+3.46, +4.04], `lr300-ft` [+2.25, +2.78]. Exclusions: the capture exclusion fires for all three (P 0.000); moot, since `time` fails.

Per model (rule fly, 200 seeds; capture / time; every model P 0.000 against pooled v2 on `time`):

| candidate | seed 0 | seed 1 | seed 2 |
| --- | --- | --- | --- |
| `lr10-ft` | 0.600 / 6.914 | 0.705 / 6.117 | 0.325 / 8.266 |
| `lr30-ft` | 0.205 / 8.885 | 0.080 / 9.508 | 0.535 / 7.407 |
| `lr300-ft` | 0.760 / 5.491 | 0.135 / 9.348 | 0.520 / 7.263 |

Other columns against v2 (pooled; Δ, P better): `lr10-ft` misfires −0.08 (0.600), grazes −0.22 (0.773), wall_shots +0.14 (0.000); `lr30-ft` misfires −0.48 (0.940), grazes −0.94 (1.000), wall_shots +0.44 (0.000); `lr300-ft` misfires +1.29 (0.000), grazes +0.86 (0.002), wall_shots +0.39 (0.000).

### Declared readings

Training-evaluation captures of 3, by step (all 3 through 100,000):

| run | 125k | 150k | 175k | 200k | 225k | 250k | 275k | 300k | 325k | 350k | 375k | 400k | 425k | 450k | 475k | 500k |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `lr10-ft` s0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 2 | 2 | 3 | 1 | 3 |
| `lr10-ft` s1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 2 | 3 | 2 | 2 | 3 | 2 |
| `lr10-ft` s2 | 1 | 3 | 0 | 1 | 2 | 0 | 0 | 0 | 0 | 1 | 2 | 3 | 3 | 3 | 3 | 1 |
| `lr30-ft` s0 | 1 | 1 | 2 | 3 | 3 | 3 | 3 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| `lr30-ft` s1 | 0 | 0 | 0 | 0 | 2 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| `lr30-ft` s2 | 3 | 2 | 3 | 3 | 3 | 2 | 3 | 3 | 2 | 2 | 1 | 2 | 3 | 3 | 3 | 3 |
| `lr300-ft` s0 | 2 | 2 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 1 | 0 | 2 | 2 | 3 | 3 | 3 |
| `lr300-ft` s1 | 1 | 2 | 1 | 1 | 2 | 0 | 1 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 1 | 2 |
| `lr300-ft` s2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 |

Training episode length (mean of each fifth of training; 500 = no capture):

| run | 1st | 2nd | 3rd | 4th | 5th |
| --- | --- | --- | --- | --- | --- |
| `lr10-ft` s0 / s1 / s2 | 269 / 352 / 296 | 415 / 462 / 421 | 499 / 500 / 480 | 500 / 500 / 496 | 487 / 493 / 440 |
| `lr30-ft` s0 / s1 / s2 | 269 / 352 / 296 | 399 / 460 / 394 | 347 / 491 / 406 | 413 / 496 / 406 | 500 / 500 / 413 |
| `lr300-ft` s0 / s1 / s2 | 269 / 352 / 296 | 330 / 395 / 351 | 324 / 465 / 377 | 368 / 491 / 379 | 379 / 498 / 417 |

| reading | `lr10-ft` | `lr30-ft` | `lr300-ft` |
| --- | --- | --- | --- |
| survives the first actor updates (125k: ≥2 of 3 in ≥2 runs) | no (2, 0, 1) | no (1, 0, 3) | **yes** (2, 1, 3) |
| final evaluation ≥2 of 3 in ≥2 runs | yes (3, 2, 1) | no (0, 0, 3) | yes (3, 2, 3) |
| last-fifth episode length < 400 in ≥2 runs | no (487, 493, 440) | no (500, 500, 413) | no (379, 498, 417) |
| keeps capturing | no | no | no |

- **Supported: not met.** Neither `lr10-ft` nor `lr30-ft` survives the first actor updates, and no condition keeps capturing.
- **Not supported: not met either.** That reading needed `lr30-ft` and `lr300-ft` both to fail at 125,000; `lr300-ft` does not fail.
- The declared rules therefore leave the hypothesis **undecided**. The "a slower actor delays the loss" case as written (only `lr300-ft` keeps capturing) is also not met, because `lr300-ft` does not keep capturing by the episode-length rule.

### What the runs show beyond the declared rules (post hoc, not a verdict)

- The early loss does depend on the actor learning rate. At 125,000 the 21 earlier fine-tuning runs all had 0 of 3; here the sums over three seeds are 3 (`lr10-ft`), 4 (`lr30-ft`), 6 (`lr300-ft`) of 9, and `lr300-ft` s2 holds 3 of 3 for 275,000 steps after the actor starts.
- The final result is not ordered by learning rate: `lr10-ft` 0.543, `lr300-ft` 0.472, control 0.407, `lr30-ft` 0.273. `lr10-ft` lost capture in all three runs (0 of 3 from about 250,000 to 325,000) and then got part of it back after 350,000; `lr30-ft` s0 held 3 of 3 from 200,000 to 300,000 and then lost it; `lr300-ft` degraded slowly in every run (episode length rising in each fifth).
- Spread between seeds within one condition (0.080 to 0.535, 0.135 to 0.760) is as large as the spread between conditions. With three seeds, the differences against `mean-ft-c` (P 1.000, 0.000, 0.996) rank these nine models; they do not establish an effect of the learning rate on the final result.
- The estimate in "Candidates" that at 1/300 the actor would need most of the run to move 0.13 near the fly was wrong. `departure.py` (reference = step 100,000, 20 reference episodes, 10 episodes per checkpoint):

| run | near-fly action change at 125k | at 500k | std near at 100k → 500k | capture (10 ep) 125k / 500k | critic's promised gain near, 125k |
| --- | --- | --- | --- | --- | --- |
| `lr10-ft` s0 | 0.154 | 0.092 | 0.054 → 0.091 | 0.1 / 0.6 | +0.017 |
| `lr10-ft` s1 | 0.618 | 0.112 | 0.121 → 0.113 | 0.0 / 0.6 | +0.193 |
| `lr10-ft` s2 | 0.158 | 0.093 | 0.063 → 0.123 | 0.2 / 0.2 | +0.011 |
| `lr30-ft` s0 | 0.080 | 0.187 | 0.054 → 0.184 | 0.5 / 0.2 | +0.009 |
| `lr30-ft` s1 | 0.302 | 0.179 | 0.121 → 0.177 | 0.0 / 0.0 | +0.063 |
| `lr30-ft` s2 | 0.102 | 0.118 | 0.063 → 0.098 | 0.3 / 0.4 | +0.014 |
| `lr300-ft` s0 | 0.079 | 0.073 | 0.054 → 0.069 | 0.4 / 0.7 | +0.014 |
| `lr300-ft` s1 | 0.079 | 0.169 | 0.121 → 0.176 | 0.6 / 0.0 | +0.015 |
| `lr300-ft` s2 | 0.043 | 0.075 | 0.063 → 0.084 | 0.9 / 0.5 | +0.010 |

  Every actor moved more than the 0.02 the reading asked for, including at 1/300 (0.04 to 0.08 within 25,000 actor updates). So `lr300-ft` is not "an unchanged v2", and a 300 times smaller learning rate reduced the near-fly movement at 125,000 by only about 2 to 3 times against the dense run's 0.13 at 1,000 steps. Across the nine runs, the final models with near-fly change at or below about 0.09 capture 0.33 to 0.76 and those at 0.11 or above capture 0.08 to 0.71; the relation is loose.
- Seed 1 is the weakest in `lr30-ft` and `lr300-ft` and in the earlier gates; its source model starts with a wider near-fly std (0.121 against 0.054 and 0.063) and a larger critic error on v2's own actions (−4.84 near).

### Reported, not gated

Capture rate with the beam reaction off (rule fly, 200 seeds) and against the neural fly (60 seeds, stimulus off / on), seeds 0 / 1 / 2:

| candidate | beam reaction off | neural, stimulus off | neural, stimulus on |
| --- | --- | --- | --- |
| `lr10-ft` | 0.850 / 0.965 / 0.400 | 0.950 / 0.967 / 0.467 | 0.950 / 0.983 / 0.467 |
| `lr30-ft` | 0.725 / 0.340 / 0.940 | 0.750 / 0.350 / 0.933 | 0.567 / 0.383 / 0.917 |
| `lr300-ft` | 0.970 / 0.765 / 0.985 | 0.983 / 0.450 / 0.967 | 0.950 / 0.583 / 0.967 |

Several models that capture 0.5 to 0.76 under version 7 capture 0.94 to 0.985 when the fly does not react to the beam (`lr300-ft` s0 and s2, `lr30-ft` s2, `lr10-ft` s1): they still aim, and what they lose is the capture after the fly startles.

### Decision

Reject all three; aimer v2 stays the aimer under version 7. Lowering the actor learning rate changes when capture is lost but did not produce a fine-tuned model that matches v2 in 500,000 steps. This issue now has 30 fine-tuning runs and none is better than v2.
