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

Not measured yet.
