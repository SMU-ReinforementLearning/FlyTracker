# Gate — aimers trained under version 7 with discount 0.999

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-27, before any model of this gate was trained. It replaces `gate.md` of this folder, whose candidate was stopped without a measurement.

Numbers known when this was written (version 7, rule fly, seeds 20000-20199): aimer v2 506/600, 4.851 s (#91); `v7-rule` (same recipe from scratch under version 7, discount 0.99) 287/600, 7.485 s (#101). Known from this issue's stopped attempt and pilot (training behaviour only, no gate seed): v2 continued under version 7 with discount 0.99 lost its captures within 2,000 steps when updates began on an empty buffer, and within 10,000-20,000 steps of updates when the buffer was first filled by the loaded policy (10,000 or 50,000 steps), in all nine runs.

The experiment was recommended by the agent and ordered by the user on 2026-11-27 ("권장안대로 다음 실험 진행해"). Threshold and exclusions are those of #101's Gate A.

## Hypothesis under test

With discount 0.99 the agent looks about 2 s ahead (one step is 0.02 s). Under version 7 about 12% of shots capture; the others startle the fly and cost the lost or beam-distance penalty for about a second. Within 2 s that bet loses against holding the beam just outside the trigger radius, although over a whole episode capturing pays (v2 earns about -12 per episode under version 7, the non-capturing policies about -24 to -29). With discount 0.999 (about 20 s, longer than the 10 s episode) capturing should pay.

A second reading of the pilot is also open: the loaded critic held the values of version 6 and misled the actor while it was being refitted. The control below separates the two.

## Questions

- **S (scratch).** Does an aimer trained from scratch under version 7 with discount 0.999 (`g999-scratch`) catch the fly faster than aimer v2, without catching fewer flies?
- **F (fine-tune).** Does aimer v2 trained further under version 7 with discount 0.999 (`g999-ft`) catch the fly faster than aimer v2 itself, without catching fewer flies?

## Baseline

- Aimer v2 under version 7. Predictions file: #91's `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567`. Not regenerated.
- Truth file: `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv` — sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

All: SAC, acceleration action, rule fire, action-change weight 1.0, environment version 7, rule fly, training seeds 0, 1, 2 (`--algo sac --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --seed <k>`). The final model is used; no checkpoint is selected.

| name | further options | gate |
| --- | --- | --- |
| `g999-scratch` | `--steps 1000000 --eval-every 50000 --gamma 0.999` | S |
| `g999-ft` | `--steps 500000 --eval-every 25000 --gamma 0.999 --init-from <v2 run of seed k> --init-warmup 50000 --init-critic-steps 50000` | F |
| `g99-ft` | as `g999-ft` with `--gamma 0.99` | reported (control) |

Fine-tuning protocol: for the first 50,000 steps the loaded v2 policy acts and nothing is updated; for the next 50,000 steps only the critic is updated; from step 100,000 on SAC updates everything. The 500,000 steps include both phases. Source models and their sha256: `2026-11-25_131050_accel-pen-rule-s0` `9836be4f13440a196896f2cd8bb00ebc1732bde09f1ab99a419f3515b69f4d81`, `2026-11-25_131049_accel-pen-rule-s1` `e2f33b51abcca5a63339dcaeba6c806ea13778f08bdef209e0ebee3c432eae49`, `2026-11-25_131049_accel-pen-rule-s2` `804af38f1eeb4b5f116e548d54f494eeffe581add29d5ca1b0bcab76ed67a02d`.

The two phase lengths were fixed here without tuning. The pilot used warm-up 10,000 and 50,000 with discount 0.99 and no critic-only phase; no run with discount 0.999 or with a critic-only phase existed when this was written, beyond a 2,400-step smoke run that checks the mechanics.

## Metric

- Per evaluation seed: `time` (seconds to capture; 10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`. A condition's value per seed is the mean over its three models.
- `mae` against the truth, lower is better; no rounding, no clip.
- Target of both gates: `time`.
- Reported, not gated: `capture`, `misfires`, `grazes`, `wall_shots`, shots per episode for the three conditions; `g99-ft` against v2 on `time` and `capture`; each condition with the beam reaction off (`diagnosis/measure_noevade.py` of #101); training curves (episode length, reward, evaluation captures by step).
- Tools: #91's `measure_v7.py` and `measure_v7.py mean`; `paired_bootstrap.py --metric mae --lower-is-better --resamples 10000 --seed 42 --threshold 0.90`.
- Where: one vast.ai instance with torch 2.15.0, stable-baselines3 2.9.2, gymnasium 1.4.0. Deterministic policies on both sides.

## Data

- Item ids: evaluation seeds 20000-20199, N = 200, rule fly, default `EnvConfig` of version 7. All must be present.
- Training evaluations use seeds from 10000; the gate's seeds are not used in training.
- Neural fly (calibrated profile, stimulus off and on), seeds 20000-20059: reported, not gated.

## Threshold

- Each gate: adopt when P(candidate better than v2) >= `0.90` by paired bootstrap, 10,000 resamples, seed 42, on `time`. Two gates are read against the same baseline; the threshold is not relaxed for either.

## Selection rule

None on the gate's seeds. If both gates pass, aimer v3 is the candidate with the lower pooled `time`; this rule is fixed now.

## Pre-declared exclusions / sensitivity checks

- Capture (both gates): P(candidate misses fewer flies than v2) < 0.10 on `capture` -> not adopted even if `time` passes.
- Per model (both gates): any of the three models with P(better than pooled v2) < 0.50 on `time` -> **undecided**.
- A missing seed or a condition with fewer than three final models is a failed run for that condition; the other conditions are still read.

## Reading for the hypothesis, declared now

Not a gate. "Keeps capturing" means both of these: in at least two of the condition's three runs, at least 2 of the 3 evaluation episodes at the final checkpoint are captures; and in at least two of the three runs the mean training episode length in the last fifth of training is below 400 steps. Anything else is "loses captures".

| `g99-ft` | `g999-ft` | reading |
| --- | --- | --- |
| loses captures | keeps capturing | the discount is the cause; supported |
| keeps capturing | keeps capturing | the misfitted critic was the cause of the pilot's collapse; the discount is not shown to matter for fine-tuning |
| loses captures | loses captures | neither reading holds for fine-tuning; reported as open |
| keeps capturing | loses captures | discount 0.999 hurts fine-tuning; reported |

For `g999-scratch` the discount reading predicts captures during training (mean episode length in the last fifth below 400 steps in at least two runs; `v7-rule` had 489-496).

## Gates

1. Offline: the bootstraps above -> P(win), CI, pooled and per model.
2. Deployed: none — nothing ships.

## Decision rule

- A gate **adopt** -> that candidate becomes aimer v3 (if both, by the selection rule). **reject** both -> v2 stays.
- **undecided** -> numbers reported, the user decides.

## Verdict

(not measured yet)
