# Gate — aimer v2 fine-tuned under environment version 7

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-27, before any model of this issue was trained. Numbers known when this was written (version 7, rule fly, seeds 20000-20199): aimer v2 (`accel-pen-rule`, trained under version 6) 506/600, 4.851 s, 0.252 wall shots per episode (#91); `v7-rule` (same recipe trained from scratch under version 7) 287/600, 7.485 s (#101). #101's diagnosis: `v7-rule` almost never captured during training; whether that is the cause of its weakness is untested.

The candidate, its length (500,000 steps) and the three models were proposed by the agent and ordered by the user on 2026-11-27 ("v2를 fine-tuning 하는 거로 학습 진행해봐", "머지까지 하고 다음 실험 진행해"). The threshold and exclusions are those of #101's Gate A, which the user approved there.

## Question

Does aimer v2, trained further under version 7 against the escaping rule fly (`v7-ft`), catch the fly faster than aimer v2 itself under version 7, without catching fewer flies?

## Baseline

- Aimer v2 under version 7. Predictions file: #91's `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567`. Not regenerated.
- Truth file: `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv` (capture 1, every other column 0, ids 20000-20199) — sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidate

`v7-ft`: three models. Model k starts from v2's model of training seed k and is trained for 500,000 steps under version 7 with the settings v2 was trained with. The final model is used; no checkpoint is selected.

```
scripts/train.py --algo sac --steps 500000 --eval-every 25000 --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --seed <k> --name v7-ft-s<k> --init-from <v2 run of seed k>
```

| k | starts from | sha256 of that `model.zip` |
| --- | --- | --- |
| 0 | `2026-11-25_131050_accel-pen-rule-s0` | `9836be4f13440a196896f2cd8bb00ebc1732bde09f1ab99a419f3515b69f4d81` |
| 1 | `2026-11-25_131049_accel-pen-rule-s1` | `e2f33b51abcca5a63339dcaeba6c806ea13778f08bdef209e0ebee3c432eae49` |
| 2 | `2026-11-25_131049_accel-pen-rule-s2` | `804af38f1eeb4b5f116e548d54f494eeffe581add29d5ca1b0bcab76ed67a02d` |

What "starts from" means: networks, optimizers and entropy coefficient are loaded; the replay buffer is empty; the first 100 steps use random actions (SAC's `learning_starts`), as in any run. No other knob is changed.

## Metric

- Per evaluation seed: `time` (seconds to capture; 10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`. The condition's value per seed is the mean over its three models.
- `mae` against the truth, lower is better; no rounding, no clip.
- Gate target: `time`.
- Reported, not gated: `capture`, `misfires`, `grazes`, `wall_shots`, shots per episode; each model against the v2 model it started from (from #91's per-model outputs, when available on disk); the same models with the beam reaction off (`diagnosis/measure_noevade.py` of #101); training curves (episode length and reward over five parts of training, `diagnosis/curves.py` of #101).
- Tools: #91's `measure_v7.py <run> --out <dir>` and `measure_v7.py mean`; `paired_bootstrap.py --metric mae --lower-is-better --resamples 10000 --seed 42 --threshold 0.90`.
- Where: one vast.ai instance with the library versions of #91's and #101's measurements (torch 2.15.0, stable-baselines3 2.9.2, gymnasium 1.4.0). Both sides are deterministic policies.

## Data

- Item ids: evaluation seeds 20000-20199, N = 200, rule fly, default `EnvConfig` of version 7. All must be present.
- Training evaluations use seeds from 10000; the gate's seeds are not used in training.
- Neural fly (calibrated profile, stimulus off and on), seeds 20000-20059: reported, not gated. It does not react to the beam.

## Threshold

- Adopt when P(`v7-ft` better than v2) >= `0.90` by paired bootstrap, 10,000 resamples, seed 42, on `time`. Below it the answer is "not adopted".

## Selection rule

None. One candidate, one length, the final models. Nothing is tuned on the gate's seeds.

## Pre-declared exclusions / sensitivity checks

- Capture: a bootstrap on `capture`. P(`v7-ft` misses fewer flies than v2) < 0.10 -> not adopted even if `time` passes.
- Per model: any of the three models with P(better than pooled v2) < 0.50 on `time` -> **undecided**.
- An episode set with a missing seed is a failed run, not a smaller N.
- A run that ends without `model.zip` is a failed run; the gate is not evaluated on fewer than three models.

## Reading for #101's diagnosis, declared now

Not a gate; written down so that the reading is not fitted afterwards.

- The diagnosis predicts that these runs experience captures from the start: mean training episode length in the first fifth of training clearly below 500 steps (v2's last fifth was 140-178; `v7-rule` stayed at 489-500).
- If captures are experienced and the gate passes, the diagnosis is supported.
- If captures are experienced and the gate does not pass, "no captures during training" is not the whole explanation of `v7-rule`'s weakness, or 500,000 steps of fine-tuning do not add to v2; the two are not separated by this run.
- If the episode length climbs back toward 500 during training, the warm start was lost; this is reported as its own finding.

## Gates

1. Offline: the bootstraps above -> P(win), CI, pooled and per model.
2. Deployed: none — nothing ships.

## Decision rule

- **adopt** -> `v7-ft` becomes aimer v3 (README, lineage).
- **reject** -> v2 stays.
- **undecided** -> numbers reported, the user decides.

## Verdict

**No verdict: the candidate was stopped and never measured.** (2026-11-27)

The three runs were started as written and stopped by the agent after about 28,000 steps. The warm start was lost at once: training episode length was 470-500 of 500 from the first 2,000 steps on in all three runs, and the 25,000-step evaluations captured 0/3 each (3/3 at step 0). This is the case the section "Reading for #101's diagnosis" names as its own finding. No gate seed was measured, so nothing here was looked at before the replacement was written.

A pilot then filled the buffer with the loaded policy first (10,000 and 50,000 steps): captures held during the filling and were lost within 10,000-20,000 steps of updates in all six runs.

This gate is replaced by `gate-gamma.md` in this folder.
