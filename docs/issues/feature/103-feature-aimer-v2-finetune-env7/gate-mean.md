# Gate — aimers trained under version 7 with the mean of the two target critics

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-28, before any model of this gate was trained. Third gate of this issue (`gate.md`: no verdict; `gate-gamma.md`: both rejected).

Numbers known when this was written (version 7, rule fly, seeds 20000-20199): aimer v2 506/600, 4.851 s (#91); `v7-rule` 287/600, 7.485 s (#101); `g99-ft` (v2 continued with SAC as it is) 0.395, 7.754 s. From `diagnosis.md` (no aimer trained): with SAC's target, the smaller of two target critics, the value the critic gives to v2's own behaviour falls about 3 below the real return in 30,000 critic updates and about 5 in 50,000; with the mean of the two it stays within 0.7. A 1,600-step smoke run checked the mechanics of `--critic-target mean`. No training run with the mean target existed.

Ordered by the user on 2026-11-28 ("고친 fine-tuning 시도해봐"). Threshold and exclusions are those of #101's Gate A.

## Hypothesis under test

Fine-tuning lost the captures because the critic undervalued the capturing policy, and it undervalued it because of the min target. If so, the same fine-tuning with the mean target keeps capturing and can improve on v2 under version 7. A second question rides along: whether the same pessimism is why training from scratch under version 7 (`v7-rule`) never came to capture.

## Questions

- **M (fine-tune).** Does aimer v2 trained further under version 7 with the mean target (`mean-ft`) catch the fly faster than aimer v2 itself, without catching fewer flies?
- **S (scratch).** Does an aimer trained from scratch under version 7 with the mean target (`mean-scratch`) catch the fly faster than aimer v2, without catching fewer flies?

## Baseline

- Aimer v2 under version 7. Predictions file: #91's `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567`. Not regenerated.
- Truth file: `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv` — sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

All: SAC, discount 0.99, acceleration action, rule fire, action-change weight 1.0, environment version 7, rule fly, training seeds 0, 1, 2 (`--algo sac --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --critic-target mean --seed <k>`). The final model is used; no checkpoint is selected.

| name | further options | gate |
| --- | --- | --- |
| `mean-ft` | `--steps 500000 --eval-every 25000 --init-from <v2 run of seed k> --init-warmup 50000` | M |
| `mean-scratch` | `--steps 1000000 --eval-every 50000` | S |
| `mean-ft-c` | as `mean-ft` plus `--init-critic-steps 50000` | reported |

`mean-ft`: for the first 50,000 steps the loaded v2 acts and nothing is updated; from then on SAC updates everything. No critic-only phase, because the loaded critic was measured to fit version 7 already. `mean-ft-c` keeps the critic-only phase of `g99-ft`, so that it differs from `g99-ft` in the target alone. Source models and their sha256 as in `gate-gamma.md` (`9836be4f…`, `e2f33b51…`, `804af38f…`). Nothing here was tuned; the lengths are those of `gate-gamma.md`.

Only the bootstrap target changes. The actor's loss still takes the smaller of the two critics at the sampled action, as in SB3.

## Metric

As in `gate-gamma.md`: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`; a condition's value per seed is the mean over its three models; `mae` against the truth, lower is better; target of both gates `time`. Reported, not gated: the other columns, `mean-ft-c` against v2, each condition with the beam reaction off, training curves, and for the fine-tuning runs the critic's value against the realised return at the episode start by checkpoint (`diagnosis/value_check.py`, seeds 20000-20029). Tools, versions and bootstrap settings as in `gate-gamma.md` (10,000 resamples, seed 42). Deterministic policies.

## Data

- Evaluation seeds 20000-20199, N = 200, rule fly, default `EnvConfig` of version 7. All must be present.
- Training evaluations use seeds from 10000.
- Neural fly (calibrated profile, stimulus off and on), seeds 20000-20059: reported, not gated.

## Threshold

- Each gate: adopt when P(candidate better than v2) >= `0.90` by paired bootstrap on `time`. Not relaxed for either gate.

## Selection rule

None on the gate's seeds. If both gates pass, aimer v3 is the candidate with the lower pooled `time`.

## Pre-declared exclusions / sensitivity checks

- Capture (both gates): P(candidate misses fewer flies than v2) < 0.10 on `capture` -> not adopted even if `time` passes.
- Per model (both gates): any of the three models with P(better than pooled v2) < 0.50 on `time` -> **undecided**.
- A missing seed or a condition with fewer than three final models is a failed run for that condition; the other conditions are still read.

## Reading for the diagnosis, declared now

Not a gate. "Keeps capturing" as defined in `gate-gamma.md`: in at least two of the three runs at least 2 of the 3 evaluation episodes at the final checkpoint are captures, and in at least two of the three runs the mean training episode length in the last fifth of training is below 400 steps. `g99-ft` (min target) lost captures by this definition.

| `mean-ft` | reading |
| --- | --- |
| keeps capturing | the min target was the cause of the loss in fine-tuning; supported |
| loses captures | the critic's drift is real but not the whole cause; reported as open (the discount, measured in `diagnosis.md` point 5, is the next candidate) |

- `mean-ft-c` keeps capturing while `g99-ft` did not: the target alone makes the difference with the critic-only phase in place.
- `mean-scratch`: the pessimism reading predicts captures during training (mean episode length in the last fifth below 400 steps in at least two runs; `v7-rule` had 489-496). If it does not, the from-scratch failure has another cause.
- Keeping the captures is not the same as passing the gate: a `mean-ft` that keeps capturing but is not faster than v2 is a reject with the reading supported.

## Gates

1. Offline: the bootstraps above -> P(win), CI, pooled and per model.
2. Deployed: none — nothing ships.

## Decision rule

- A gate **adopt** -> that candidate becomes aimer v3 (if both, by the selection rule). **reject** both -> v2 stays.
- **undecided** -> numbers reported, the user decides.

## Verdict

Measured 2026-11-28 (UTC) on the training instance, commit 96b8477. Bootstraps: `paired_bootstrap.py`, 10,000 resamples, seed 42, N = 200. All nine runs finished and were measured (9 models, 36 measurement outputs, gate files match the hashes taken on the instance).

### Measured (rule fly, seeds 20000-20199, three models pooled)

| condition | capture | time (s) | shots/ep | grazes | wall shots | beam reaction off: capture / time |
| --- | --- | --- | --- | --- | --- | --- |
| aimer v2 (#91; reaction off from #101's diagnosis) | 0.843 | 4.851 | 7.06 | 5.928 | 0.252 | 0.982 / 2.611 |
| `mean-scratch` | 0.578 | 6.635 | 7.11 | 5.922 | 0.543 | 0.880 / 4.205 |
| `mean-ft` | 0.218 | 8.831 | 3.80 | 3.065 | 0.460 | 0.517 / 6.933 |
| `mean-ft-c` (reported) | 0.407 | 7.757 | 6.09 | 5.043 | 0.588 | 0.805 / 4.914 |

Per model, capture / time: `mean-scratch` s0 0.330 / 8.305, s1 0.760 / 5.385, s2 0.645 / 6.215. `mean-ft` s0 0.180 / 9.117, s1 0.050 / 9.748, s2 0.425 / 7.629. `mean-ft-c` s0 0.530 / 6.981, s1 0.200 / 9.128, s2 0.490 / 7.161.

### Gate M — `mean-ft` against v2 on `time`

8.831 against 4.851, Δ +3.980, 95% CI [+3.665, +4.286], P(better) 0.000. Miss rate 0.782 against 0.157, P(fewer misses) 0.000. Per model Δ +4.266, +4.897, +2.778, P 0.000 each. **Reject**; the capture exclusion fires.

### Gate S — `mean-scratch` against v2 on `time`

6.635 against 4.851, Δ +1.784, 95% CI [+1.502, +2.064], P(better) 0.000. Miss rate 0.422 against 0.157, P(fewer misses) 0.000. Per model Δ +3.454 (P 0.000), +0.534 (P 0.006), +1.364 (P 0.000). **Reject**; the capture exclusion fires.

Reported: `mean-ft-c` against v2 on `time` 7.757 against 4.851, Δ +2.906 [+2.602, +3.205], P 0.000; per model +2.130, +4.277, +2.310, P 0.000 each. Misfires and grazes per episode are lower than v2 in `mean-ft` and `mean-ft-c` only because they shoot less and capture less.

**Aimer v2 stays. There is no aimer v3.**

### Training curves (mean over five equal parts of training)

| run | episode length (of 500) | episode reward | final evaluation |
| --- | --- | --- | --- |
| `mean-scratch` s0 | 499, 495, 492, 491, 483 | -45, -34, -32, -28, -27 | 1/3 |
| `mean-scratch` s1 | 500, 498, 497, 492, 488 | -53, -31, -29, -35, -28 | 3/3 |
| `mean-scratch` s2 | 500, 498, 490, 480, 482 | -48, -28, -27, -25, -25 | 2/3 |
| `mean-ft` s0 | 316, 500, 500, 500, 500 | -22, -58, -63, -44, -40 | 1/3 |
| `mean-ft` s1 | 386, 497, 500, 500, 500 | -25, -50, -56, -52, -42 | 0/3 |
| `mean-ft` s2 | 336, 494, 500, 500, 497 | -18, -57, -59, -43, -30 | 2/3 |
| `mean-ft-c` s0 | 269, 436, 500, 499, 471 | -16, -44, -55, -44, -39 | 2/3 |
| `mean-ft-c` s1 | 352, 463, 500, 500, 500 | -20, -52, -71, -58, -45 | 1/3 |
| `mean-ft-c` s2 | 296, 434, 499, 498, 496 | -13, -38, -51, -44, -43 | 2/3 |

Evaluations (3 episodes): `mean-ft` held 3/3 through step 50,000 (the warm-up) and fell to 0-1/3 at step 75,000. `mean-ft-c` held 3/3 through step 100,000 (warm-up and critic-only phase) and fell to 0-1/3 at step 125,000. Both are the first checkpoint after the actor began to be updated, as in `g99-ft`.

### Reading declared before training

- `mean-ft`: final evaluation captures in one of three runs; last-fifth episode length 500, 500, 497 -> **loses captures**. Row of the table: the critic's drift under the min target is real but not the whole cause of the loss in fine-tuning.
- `mean-ft-c`: final evaluation captures in two of three runs, but last-fifth episode length 471, 500, 496 -> **loses captures**, as `g99-ft` did. With the critic-only phase in place the target alone does not make the difference.
- `mean-scratch`: last-fifth episode length 483, 488, 482, not below 400 in any run. **The prediction failed**: training episodes with sampled actions still almost never end in a capture (`v7-rule` had 489-496).

### What this does and does not show

- Replacing the min of the two critics by their mean does not make fine-tuning keep v2's captures. The pessimism of the min target measured in `diagnosis.md` is real (it is absent in `mean-ft-c`'s critic-only phase: q0 -9.4 against a real -8.7 at step 75,000 in s0, -8.6 against -9.1 at step 100,000 in s2), but removing it does not stop the collapse.
- Measured during this run on copied checkpoints (30 episodes, sampled actions): once the actor is updated under the mean target the critic errs the other way. `mean-ft` s0 at step 75,000: capture 0.10, real start return -11.9, q0 -5.1. `mean-ft-c` at step 125,000: s0 capture 0.03, real -14.8, q0 -6.3; s2 capture 0.03, real -14.2, q0 -4.0. The min target undervalued what v2 does; the mean target overvalues what the actor moves to. Either way the actor leaves the capturing policy within 25,000 steps of its first update. These checkpoint measurements are single seeds and were not declared; they are a lead, not a result.
- So the loss in fine-tuning is not explained by the direction of the critic's bias alone. Open candidates, none measured: the value near the fly is sharply two-valued under version 7 and any critic error there moves the actor off a narrow optimum; the actor's update itself (it still uses the min of the critics) or the entropy term pushes it off; the warm-up buffer holds only v2's actions, so the critic has no data on the actions the actor moves to.
- Post hoc, not declared: `mean-scratch` against `v7-rule` (#101: same settings, min target; `gate/v7-rule.csv` sha256 c51d1ddb...). Time 6.635 against 7.485, Δ -0.850 [-1.153, -0.547], P(better) 1.000; capture 0.578 against 0.478, P(fewer misses) 1.000. The spread between seeds is as large as the difference (`mean-scratch` 0.330-0.760, `v7-rule` 0.325-0.690) and the bootstrap resamples episodes, not training seeds, so with three seeds each this is weak evidence that the mean target helps from scratch. It is far from v2 either way.
- Fine-tuning from v2 (0.218, 0.407) ends below training from scratch (0.578) in the same number or fewer steps. Starting from v2 is not an advantage under SAC as configured here.

### Neural fly (reported; 60 episodes, seeds 20000-20059; capture / time)

| condition | stimulus off (s0, s1, s2) | stimulus on (s0, s1, s2) |
| --- | --- | --- |
| `mean-scratch` | 0.683 / 6.063, 0.950 / 3.403, 0.983 / 4.048 | 0.650 / 6.025, 0.983 / 3.112, 0.967 / 3.907 |
| `mean-ft` | 0.300 / 8.601, 0.200 / 9.202, 0.933 / 4.831 | 0.367 / 8.119, 0.200 / 8.957, 0.917 / 4.593 |
| `mean-ft-c` | 0.817 / 5.046, 0.567 / 7.402, 0.900 / 4.810 | 0.900 / 4.589, 0.533 / 7.169, 0.767 / 5.238 |

Deployed gate: none.

### Reproduce

Gate files: `gate-mean/*.csv`, `gate-mean/models/*.csv` (sha256 of the pooled files: `mean-ft.csv` 0020f4b1..., `mean-ft-c.csv` 5adea891..., `mean-scratch.csv` 6a775ff8...). Bootstrap command as in `gate-gamma.md` with these files as B.
