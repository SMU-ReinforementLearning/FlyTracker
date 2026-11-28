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

Measured 2026-11-27 (UTC) on the training instance, commit 26f16c1. Bootstraps: `paired_bootstrap.py`, 10,000 resamples, seed 42, N = 200. All nine runs finished and were measured.

### Measured (rule fly, seeds 20000-20199, three models pooled)

| condition | capture | time (s) | shots/ep | grazes | wall shots | beam reaction off: capture / time |
| --- | --- | --- | --- | --- | --- | --- |
| aimer v2 (#91; reaction off from #101's diagnosis) | 0.843 | 4.851 | 7.06 | 5.928 | 0.252 | 0.982 / 2.611 |
| `g999-scratch` | 0.000 | 10.000 | 0.27 | 0.155 | 0.103 | 0.033 / 9.884 |
| `g999-ft` | 0.000 | 10.000 | 0.35 | 0.222 | 0.115 | 0.003 / 9.991 |
| `g99-ft` (control) | 0.395 | 7.754 | 5.11 | 4.223 | 0.437 | 0.715 / 5.345 |

Per model, capture / time: `g99-ft` s0 0.470 / 7.180, s1 0.180 / 9.089, s2 0.535 / 6.993. `g999-ft` and `g999-scratch`: every model 0.000 / 10.000.

### Gate S — `g999-scratch` against v2 on `time`

10.000 against 4.851, Δ +5.149, 95% CI [+4.825, +5.460], P(better) 0.000. Miss rate 1.000 against 0.157, P(fewer misses) 0.000. Every model P 0.000. **Reject**; the capture exclusion fires.

### Gate F — `g999-ft` against v2 on `time`

10.000 against 4.851, Δ +5.149, 95% CI [+4.825, +5.460], P(better) 0.000. Miss rate 1.000 against 0.157, P(fewer misses) 0.000. Every model P 0.000. **Reject**; the capture exclusion fires.

Reported: `g99-ft` against v2 on `time` 7.754 against 4.851, Δ +2.903 [+2.576, +3.233], P 0.000; per model +2.329, +4.238, +2.142, P 0.000 each.

**Aimer v2 stays. There is no aimer v3.**

### Training curves (mean over five equal parts of training)

| run | episode length (of 500) | episode reward | final evaluation |
| --- | --- | --- | --- |
| `g999-scratch` s0 | 500, 500, 500, 500, 500 | -63, -68, -73, -73, -73 | 0/3 |
| `g999-scratch` s1 | 500, 500, 500, 500, 500 | -60, -45, -38, -37, -37 | 0/3 |
| `g999-scratch` s2 | 500, 500, 500, 500, 500 | -67, -55, -62, -69, -73 | 0/3 |
| `g999-ft` s0 | 269, 438, 500, 500, 500 | -16, -48, -63, -63, -63 | 0/3 |
| `g999-ft` s1 | 352, 464, 500, 500, 500 | -20, -53, -72, -74, -71 | 0/3 |
| `g999-ft` s2 | 296, 436, 499, 500, 500 | -13, -41, -62, -57, -62 | 0/3 |
| `g99-ft` s0 | 269, 400, 421, 420, 410 | -16, -32, -37, -39, -37 | 3/3 |
| `g99-ft` s1 | 352, 464, 499, 491, 488 | -20, -44, -54, -53, -45 | 0/3 |
| `g99-ft` s2 | 296, 424, 448, 496, 498 | -13, -31, -37, -54, -33 | 3/3 |

The first part of each fine-tuning run is the warm-up and the critic-only phase, in which the loaded v2 acts unchanged: episode length 269-352, reward -13 to -20. Evaluations stayed 3/3 through step 100,000 in all six fine-tuning runs and fell at step 125,000, the first checkpoint after the actor began to be updated.

### Reading declared before training

- `g99-ft`: final evaluation captures in two of three runs, but the mean training episode length in the last fifth is 410, 488, 498, not below 400 in any run -> **loses captures**.
- `g999-ft`: **loses captures** (0/3 in every run, episode length 500).
- Row of the table: loses / loses -> **neither reading holds for fine-tuning; reported as open.**
- `g999-scratch`: the discount reading predicted captures during training; episode length stayed at 500 in all three runs. **The prediction failed.**

### What this does and does not show

- The discount hypothesis is not supported. Discount 0.999 did worse than 0.99 in both forms. It is not cleanly refuted either: with 0.999 SAC did not even learn to keep the fly in view in two of three from-scratch runs (reward -73; `v7-rule` reached about -27), so these runs say that SAC with discount 0.999 learns little here, not what a longer horizon would prefer.
- A misfitted critic at the start is not the whole cause of the pilot's collapse: with 50,000 critic-only steps the evaluations still fell within 25,000 steps of actor updates.
- New and measured: fine-tuning made the policy worse by SAC's own measure. The loaded v2, acting with sampled actions under version 7, earned -13 to -20 per training episode; after 400,000 steps of updates the same runs earned -33 to -45 (`g99-ft`). The updates did not find a policy that pays better without capturing; they lost a policy that paid better. So "not capturing is what the reward prefers" does not hold for this reward as measured, and #101's "captures were never met" does not hold either: these runs met captures for 100,000 steps and for some time after.
- Open: why SAC's policy improvement degrades a capturing policy under version 7. Not measured here. Candidates: the value of states near the fly is sharply two-valued under version 7 (a shot either captures or sends the fly away) and the critic's error there misleads the actor; or the entropy-regularised policy's noise is enough to turn captures into grazes once the actor moves at all.
- `g99-ft` is also worse than v2 with the beam reaction off (0.715 against 0.982): training under version 7 cost skill against the easy fly as well, as with `v7-rule`.

### Neural fly (reported; 60 episodes, seeds 20000-20059)

`g99-ft` s0, s1, s2: stimulus off 0.933 / 4.830 s, 0.500 / 7.734 s, 0.917 / 4.943 s; stimulus on 0.967 / 4.204 s, 0.500 / 7.202 s, 0.900 / 4.415 s. `g999-ft` and `g999-scratch`: 0.000 / 10.000 s in every model and both settings.

Deployed gate: none.
