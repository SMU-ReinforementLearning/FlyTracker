# Gate — a critic target between the minimum and the mean, under version 7

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-29 (UTC), before any model of this gate was trained. Seventh gate document of this issue.

Why: `diagnosis.md`, Follow-up 4. With SB3's default critic target (minimum of two critics) the fine-tuning procedure keeps aimer v2 in its own environment and loses captures under version 7 (`g99-ft`, 0.395 / 7.754 s). Under version 7 the critic values v2's actions near the fly about 12 below the measured return and the actor moves away from the fly. With the mean target the critic errs upward and v2 is lost in both environments. The agent's reading is that the minimum undervalues the states near the fly and that this is what pulls the actor away. The user chose to test it ("1번으로 진행해").

Numbers known when this was written: everything in `gate-control.md` and `diagnosis.md`. A 1,600-step smoke run checked the option (weight 1 = default, weight 0 = mean target, identical critic parameters). No training run with a weight strictly between 0 and 1 existed beyond that smoke run, and nothing was measured on it.

## Question

Does a model fine-tuned from aimer v2 under version 7 with a critic target between the minimum and the mean catch the fly faster than aimer v2?

## Baseline

Aimer v2 under version 7, `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567` (0.843 / 4.851 s). Truth `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv`, sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

Training seeds 0, 1, 2; source models and sha256 as in `gate-gamma.md`. Command of `g99-ft` plus the weight: `--algo sac --steps 500000 --eval-every 25000 --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --init-from <v2 run of seed k> --init-warmup 50000 --init-critic-steps 50000 --seed <k> --critic-min-weight <W>`. The final model is used; no checkpoint is selected.

| name | W (weight of the minimum) |
| --- | --- |
| `mix75` | 0.75 |
| `mix50` | 0.50 |
| `mix25` | 0.25 |

The two ends exist already and are not retrained: W = 1 is `g99-ft` (`gate-gamma.md`), W = 0 is `mean-ft-c` (`gate-mean.md`). They ran on other instances and commits, so comparisons with them are reported, not gated.

## Metric

As in `gate-gamma.md`: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`; mean over the three models of a candidate; `mae` against the truth; paired bootstrap, 10,000 resamples, seed 42; deterministic policies. Each model is also measured with the beam reaction off and against the neural fly, reported only.

## Data

Evaluation seeds 20000-20199, N = 200, rule fly, version 7. Training evaluations use seeds from 10000.

## Gate

- A candidate passes when P(better than v2) >= `0.90` on `time`.
- Exclusions as in `gate-lr.md`: P(misses fewer flies than v2) < 0.10 on `capture` -> not adopted; any model with P(better than pooled v2) < 0.50 on `time` -> undecided; a missing seed or fewer than three final models is a failed run.
- Three candidates are three looks. If more than one passes, the one with the largest W (closest to SAC's default) is the candidate for aimer v3; the others are reported. A single pass among three at P between 0.90 and 0.95 is reported as "passes, three looks" and needs a repeat with new training seeds before v3 is named.

## Reading of the hypothesis, declared now

Measured with `departure.py` (reference step 100,000, 20 episodes, band "near") and the training evaluations, per candidate:

- **The gap shrinks**: in at least two of three seeds the critic's value of v2's actions near the fly at step 100,000 is at least 3 closer to the measured return than `g99-ft`'s of the same seed (-11.5, -12.7, -12.2).
- **The actor stays**: action change near the fly at step 125,000 at most 0.10 in at least two of three seeds (`v6-ft-min` 0.04, 0.08, 0.04; `g99-ft` 0.18, 0.37, 0.22).
- **Keeps capturing**: as in `gate-gamma.md` (final evaluation at least 2 of 3 in at least two runs, and last-fifth training episode length below 400 in at least two runs).

Conclusions, fixed now:

| observed | conclusion |
| --- | --- |
| some candidate: the gap shrinks and it keeps capturing | the reading is supported (not proven: one change, nine runs) |
| some candidate: the gap shrinks, and no candidate keeps capturing | the reading is not supported: a critic closer to the return near the fly does not keep the aimer |
| no candidate: the gap shrinks | the critic target is not what makes the gap; the reading stays untested |
| a candidate keeps capturing without the gap shrinking | reported as unexplained |

Passing the gate and supporting the reading are separate: a candidate can keep capturing and still not beat v2.

Reported next to it: training evaluations by step, training episode length and reward in five parts, `departure.py` at 100,000, 125,000 and 500,000 (all three bands, so that an upward error where the fly is far or lost is seen), each candidate against `g99-ft` and `mean-ft-c` on `time` and `capture`.

## Verdict

Measured 2026-11-29 (UTC) on vast.ai instance 63203256 (bundle of commit aa009c8), nine runs, none failed, all 36 measurement outputs present; the instance was destroyed after the hashes matched. Files in `gate-mix/` (6 pooled, 18 per model). Bootstraps: `runs/_ops103/boot_mix.sh`.

**Decision: all three candidates are rejected. The reading is not supported: the critic's gap near the fly shrinks with the weight, and no candidate keeps capturing. Aimer v2 stays.**

### Gate (version 7, rule fly, 200 seeds; v2 0.843 / 4.851 s)

| candidate | pooled capture / time | models (seed 0, 1, 2) capture / time | P(better than v2) time | capture |
| --- | --- | --- | --- | --- |
| `mix75` | 0.488 / 7.419 | 0.650 / 6.302, 0.270 / 8.853, 0.545 / 7.102 | 0.000 | 0.000 |
| `mix50` | 0.398 / 7.713 | 0.600 / 6.394, 0.190 / 9.005, 0.405 / 7.741 | 0.000 | 0.000 |
| `mix25` | 0.447 / 7.602 | 0.705 / 5.884, 0.325 / 8.539, 0.310 / 8.383 | 0.000 | 0.000 |

Every model has P 0.000 on time against pooled v2. The capture exclusion fires for all three. sha256: `mix75.csv` `064159c4…`, `mix50.csv` `86d2e625…`, `mix25.csv` `3ba0828a…` (full values in `boot_mix.sh`'s output; the files are in the commit).

Reported: misfires / grazes / wall shots per episode: `mix75` 6.155 / 5.538 / 0.567, `mix50` 5.245 / 4.713 / 0.497, `mix25` 6.062 / 5.452 / 0.578 (v2 6.205 / 5.928 / 0.252). With the beam reaction off: `mix75` 0.813 / 4.858, `mix50` 0.787 / 4.910, `mix25` 0.843 / 4.601 (v2 0.982 / 2.611).

Against the two ends (other instances and commits, reported): `g99-ft` (W = 1) 0.395 / 7.754, `mean-ft-c` (W = 0) 0.407 / 7.757. P(better) on time against `g99-ft`: `mix75` 0.993, `mix50` 0.616, `mix25` 0.861; against `mean-ft-c`: 0.984, 0.604, 0.838. The five weights give capture 0.395, 0.488, 0.398, 0.447, 0.407 from W = 1 to W = 0: no trend with the weight.

### Reading of the hypothesis, by the rules declared above

| candidate | critic value of v2's actions minus measured return, near, step 100,000 (`g99-ft`: -11.5, -12.7, -12.2) | the gap shrinks (at least 3 closer in two seeds) | action change near the fly at 125,000 | the actor stays (at most 0.10 in two seeds) | final evaluation (of 3) | last-fifth episode length | keeps capturing |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mix75` | -9.0, -10.1, -9.5 | no (2.5, 2.5, 2.6 closer) | 0.20, 0.33, 0.22 | no | 2, 0, 3 | 415, 500, 437 | no |
| `mix50` | -6.7, -8.0, -7.4 | yes | 0.15, 0.35, 0.22 | no | 3, 3, 3 | 371, 500, 415 | no |
| `mix25` | -4.9, -6.3, -5.5 | yes | 0.21, 0.59, 0.21 | no | 2, 1, 2 | 459, 498, 436 | no |

Row of the declared table: "some candidate: the gap shrinks, and no candidate keeps capturing" -> **the reading is not supported: a critic closer to the return near the fly does not keep the aimer.** `mix25`'s gap (-4.9 to -6.3) is in the range of `v6-ft-min`'s (-2.6 to -5.9), which kept v2.

### Training evaluations (captures of 3)

| run | 100k | 125k | 150k | 200k | 250k | 300k | 350k | 400k | 450k | 500k |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `mix75` s0 | 3 | 1 | 2 | 2 | 3 | 2 | 3 | 2 | 3 | 2 |
| `mix75` s1 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| `mix75` s2 | 3 | 1 | 1 | 2 | 2 | 3 | 2 | 1 | 2 | 3 |
| `mix50` s0 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 2 | 3 | 3 |
| `mix50` s1 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 3 |
| `mix50` s2 | 3 | 0 | 0 | 3 | 2 | 2 | 3 | 3 | 3 | 3 |
| `mix25` s0 | 3 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 3 | 2 |
| `mix25` s1 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 2 | 1 |
| `mix25` s2 | 3 | 0 | 1 | 2 | 1 | 1 | 3 | 3 | 2 | 2 |

All nine runs drop at 125,000, the first evaluation after the actor is released. Training episode length in five parts: `mix75` 269/432/464/445/415, 352/464/494/495/500, 296/427/436/420/437; `mix50` 269/397/412/398/371, 352/463/500/500/500, 296/431/444/439/415; `mix25` 269/439/500/492/459, 352/464/500/500/498, 296/428/474/468/436.

### `departure.py`, other bands and the end (20 episodes; seeds 0, 1, 2)

| candidate | gap at 125,000, near / far / lost (seed 0; seed 1; seed 2) | gap near at 500,000 | action change near at 500,000 |
| --- | --- | --- | --- |
| `mix75` | -6.6 / -5.3 / -0.9; -6.5 / -3.9 / -3.1; -6.4 / -3.5 / -2.4 | -9.7, -7.8, -8.6 | 0.15, 0.23, 0.17 |
| `mix50` | -4.9 / -3.4 / +0.7; -4.5 / -2.0 / +0.3; -3.5 / -0.6 / -0.1 | -6.5, -6.9, -6.8 | 0.15, 0.19, 0.17 |
| `mix25` | -2.5 / -0.5 / +3.3; +3.2 / +7.8 / +3.4; -1.9 / +1.3 / +2.2 | -6.3, -6.1, -5.2 | 0.07, 0.17, 0.18 |

With W = 0.25 the value rises above the measured return away from the fly right after release (seed 1 in every band), as with the mean target.

### Post hoc (not declared; not a gate result)

- The level of the critic's value does not decide whether the actor leaves: the gap at release runs from -12 (W = 1) to -5 (W = 0.25) and the action change near the fly at 125,000 is 0.15 to 0.59 for every weight (`v6-ft-min`, beam reaction off: 0.04 to 0.08).
- Training seed 1 is the worst model in every candidate (0.270, 0.190, 0.325) and in `g99-ft` (0.180). Its source model has the largest action standard deviation near the fly at release (0.12 against 0.05 and 0.06).
- Several runs lose the captures at release and get part of them back later (`mix50` s2 from 200,000, `mix25` s0 from 325,000). None comes back to v2's level in 500,000 steps.

### What stays open

Why the actor moves away from v2's actions near the fly within 25,000 steps of updates under version 7 and not with the beam reaction off. Ruled out as sole causes by this issue's runs: the discount (`gate-gamma.md`), the actor's learning rate and the length of the critic-only phase (confounded with the mean target; `gate-lr.md`, `gate-control.md`), and now the level of the critic target. No next experiment is declared here.
