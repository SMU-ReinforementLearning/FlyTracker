# Gate — aimers trained under version 7 with less action noise, a larger capture reward, or both

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-28 (UTC), before any model of this gate was trained. Fourth gate of this issue (`gate.md`: no verdict; `gate-gamma.md` and `gate-mean.md`: all rejected).

Numbers known when this was written (version 7, rule fly, seeds 20000-20199, capture / time): aimer v2 0.843 / 4.851 s; `mean-scratch` 0.578 / 6.635 s; `mean-ft` 0.218 / 8.831 s; `mean-ft-c` 0.407 / 7.757 s (`gate-mean.md`). From `diagnosis/behaviour.py` (no aimer trained, 20-40 episodes, single runs):

- Models trained under version 7 capture only without their sampling noise: `mean-scratch` s1 0.70 deterministic, 0.05 sampled; s2 0.73 against 0.13. v2: 0.925 against 0.85-0.90. Action std with the beam within 5 mm of the fly: v2 0.057, `mean-scratch` 0.105-0.120.
- In the start-state discounted return of v2 (-8.4) the capture term is +1.6; v2's aim with firing switched off earns -10.2 (s0) and -9.4 against -9.05 (s1). Shooting is worth 0.35-1.8, against critic errors of 5-10 measured earlier.

A 1,600-step smoke run checked the mechanics of `--target-entropy` and `--reward capture=50`. No training run with either existed.

Ordered by the user on 2026-11-28 ("둘 다 진행해봐. 둘 다 적용한 것도"). Threshold and exclusions are those of #101's Gate A.

## Hypotheses under test

- **Noise.** Under version 7 a shot spoiled by the sampling noise startles the fly, so training almost never meets a capture and nothing pushes the noise down near the fly. If so, a lower entropy target lets training episodes end in captures and the trained aimer improves.
- **Reward.** The capture is too small a part of what SAC optimises (discount 0.99) to stand out from the critic's error. If so, a capture reward of 50 instead of 10 makes capturing worth learning and keeping.
- Both together may be needed; the combination is trained too.

## Questions

Six gates, each against aimer v2 on `time` without catching fewer flies: does the candidate catch the fly faster than aimer v2?

## Baseline

- Aimer v2 under version 7. Predictions file: #91's `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567`. Not regenerated.
- Truth file: `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv` — sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

All: SAC, discount 0.99, mean critic target, acceleration action, rule fire, action-change weight 1.0, environment version 7, rule fly, training seeds 0, 1, 2 (`--algo sac --eval-episodes 3 --device cpu --control accel --fire rule --critic-target mean --seed <k>`). The final model is used; no checkpoint is selected.

| name | change | reward option | further options |
| --- | --- | --- | --- |
| `ent-scratch` | noise | `--reward action_change=1.0` | `--target-entropy -4 --steps 1000000 --eval-every 50000` |
| `cap-scratch` | reward | `--reward action_change=1.0 capture=50` | `--steps 1000000 --eval-every 50000` |
| `entcap-scratch` | both | `--reward action_change=1.0 capture=50` | `--target-entropy -4 --steps 1000000 --eval-every 50000` |
| `ent-ft` | noise | as `ent-scratch` | `--target-entropy -4 --steps 500000 --eval-every 25000 --init-from <v2 run of seed k> --init-warmup 50000 --init-critic-steps 50000` |
| `cap-ft` | reward | as `cap-scratch` | as `ent-ft` without `--target-entropy` |
| `entcap-ft` | both | as `entcap-scratch` | as `ent-ft` |

- The controls are in `gate-mean.md`: `mean-scratch` for the three from-scratch candidates and `mean-ft-c` for the three fine-tuning ones differ from them in the stated change alone (same code path, same lengths, same seeds). They are not retrained.
- Entropy target: SB3's default is minus the number of action values, here -2 (v2 was trained with it too). -4 lowers the mean entropy per action value by 1 nat, a factor of about 0.37 on the standard deviation, which would bring 0.11 near the fly to about v2's 0.057. One value, chosen from that arithmetic, not tuned.
- Capture reward 50: five times the default, which scales v2's capture term of +1.6 to about +8, the size of the critic's measured error. One value, not tuned.
- Fine-tuning keeps the critic-only phase because with capture 50 the loaded critic's values are wrong by construction; `ent-ft` keeps it too so the three differ only in the stated change. The loaded entropy coefficient is kept and adapts toward the new target once the actor is updated.
- Source models and their sha256 as in `gate-gamma.md` (`9836be4f…`, `e2f33b51…`, `804af38f…`).
- The capture reward changes training only. The measurement (capture, time, shots) does not use the reward.

## Metric

As in `gate-gamma.md`: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`; a condition's value per seed is the mean over its three models; `mae` against the truth, lower is better; target of every gate `time`. Reported, not gated: the other columns, each candidate against its control (`mean-scratch` or `mean-ft-c`) on `time` and `capture`, each condition with the beam reaction off, training curves, and `diagnosis/behaviour.py` on the final models (sampled against deterministic capture, action std near the fly). Tools, versions and bootstrap settings as in `gate-gamma.md` (10,000 resamples, seed 42). Deterministic policies.

## Data

- Evaluation seeds 20000-20199, N = 200, rule fly, default `EnvConfig` of version 7. All must be present.
- Training evaluations use seeds from 10000.
- Neural fly (calibrated profile, stimulus off and on), seeds 20000-20059: reported, not gated.

## Threshold

- Each gate: adopt when P(candidate better than v2) >= `0.90` by paired bootstrap on `time`. Not relaxed for any gate.
- Six candidates are looked at once. With six looks a single pass at 0.90 is weaker evidence than one look; a candidate that passes with P below 0.99 is reported as passing and flagged for a repeat with new training seeds before it is named aimer v3.

## Selection rule

None on the gate's seeds. If more than one gate passes, aimer v3 is the passing candidate with the lowest pooled `time`.

## Pre-declared exclusions / sensitivity checks

- Capture (every gate): P(candidate misses fewer flies than v2) < 0.10 on `capture` -> not adopted even if `time` passes.
- Per model (every gate): any of the three models with P(better than pooled v2) < 0.50 on `time` -> **undecided**.
- A missing seed or a condition with fewer than three final models is a failed run for that condition; the other conditions are still read.

## Reading for the diagnosis, declared now

Not a gate.

- **Noise reading**, on the training curves: with `--target-entropy -4` training episodes end in captures. Supported when the mean training episode length in the last fifth of training is below 400 steps in at least two of the three runs of `ent-scratch` (`mean-scratch` had 483, 488, 482). The same count is reported for the other five candidates.
- **Reward reading**: the same criterion on `cap-scratch`. Training episode reward is not comparable across capture rewards and is not used.
- "Keeps capturing" for the fine-tuning candidates as in `gate-gamma.md`: at least two of three runs with at least 2 of 3 final-evaluation captures, and at least two of three runs with last-fifth episode length below 400.
- A candidate can support its reading and still fail its gate (it captures in training but is not faster than v2). That is a reject with the reading supported.
- If neither reading is supported in any candidate, the two causes named in the analysis are not what holds SAC back under version 7, and the analysis is reported as wrong on that point.

## Verdict

Not measured yet.
