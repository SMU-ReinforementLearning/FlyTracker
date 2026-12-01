# Gate — a learned correction to the aim during the shot, on top of aimer v2, under version 7

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-29 (UTC), before any model of this gate was trained.

Why: the probe of #106 (commit b94f164). With aimer v2 aiming and the rule firing as usual, and the rule tracker turning from the step that fires until the shot ends, the three v2 models caught 549/600 in 4.233 s against 506/600 in 4.852 s for v2 alone (rule fly, version 7, seeds 20000-20199). The user proposed to put a network in that place ("쏠때만 다른 네트워크 사용해서, 놀라 도망가는 초파리를 잘맞추는 방법을 따로 운용하는 거 어때?").

Numbers known when this was written:

- The probe's numbers above, reproduced in this branch with `measure_shot.py` (zero correction): 0.920 / 4.182 s, 0.895 / 4.458 s, 0.930 / 4.060 s; pooled 0.915 / 4.233 s.
- A calibration without training, on seeds 30000-30099 (not the gate's seeds): the correction is a uniform random pair in [-1, 1] times a scale, each step of a shot. Capture rate of the three v2 models: scale 0: 0.92, 0.93, 0.96; 0.01: 0.80, 0.83, 0.88; 0.02: 0.06, 0.07, 0.05; 0.05 and above: 0.00. The scale is in units of the environment's turn action (1 = the largest turn rate, 180 deg/s yaw and 120 deg/s pitch). Random corrections of 2% of the largest rate lose nearly every shot.
- A smoke run of 1,500 steps checked that training runs and that the saved pair loads; nothing was measured on it beyond 5 episodes to see the loader work.

## Question

Does aimer v2 with a learned correction during the shot catch the fly faster than aimer v2 with the rule tracker alone during the shot?

## Baselines

Both frozen. Truth `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv`, sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

- **v2 + shot-rule** (the gate's baseline): `gate/v2-shot-rule.csv`, sha256 `6605bfcfa0ff4bce8fc6ed4e2e1d6ade8f0e268cb3fea2469a1c5dc25831d7bf` (0.915 / 4.233 s), the seed-by-seed mean of `gate/models/v2-shot-rule-s{0,1,2}.csv`.
- **Aimer v2** (reported): `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567` (0.843 / 4.851 s).

## Candidates

Training seeds 0, 1, 2; the model of training seed k uses the v2 model of seed k as its base (sha256 9836be4f..., e2f33b51..., 804af38f..., as in #106's `output.txt`). Command: `--algo sac --steps 500000 --eval-every 25000 --eval-episodes 3 --device cpu --shot-base <v2 run of seed k> --shot-scale <S> --seed <k>`; everything else is the default of `scripts/train.py` (SAC of SB3 2.9.2 from scratch, networks 256,256, default reward, rule fly, version 7). The final model is used; no checkpoint is selected.

| name | S | why this value |
| --- | --- | --- |
| `shot005` | 0.005 | below the scale at which random corrections cost captures |
| `shot010` | 0.01 | random corrections cost 4 to 12 points of capture |
| `shot020` | 0.02 | random corrections lose nearly every shot; the policy has to learn to keep still before it can gain |

In a shot, while the fly is visible: turn = clip(rule tracker's turn + S x policy action, -1, 1). Outside a shot the policy's action is not used. The policy observes the environment's full observation.

## Metric

As in #103's gates: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`, measured with #91's `measure_v7.py`; mean over the three models of a candidate; `mae` against the truth; paired bootstrap, 10,000 resamples, seed 42; deterministic policies. Each model is also measured with the beam reaction off and against the neural fly, reported only.

## Data

Evaluation seeds 20000-20199, N = 200, rule fly, version 7. Training evaluations use seeds from 10000.

## Gate

- A candidate passes when P(better than v2 + shot-rule) >= `0.90` on `time`.
- Exclusions: P(misses fewer flies than v2 + shot-rule) < 0.10 on `capture` -> not adopted; any model with P(better than the pooled baseline) < 0.50 on `time` -> undecided; a missing seed or fewer than three final models is a failed run.
- Three candidates are three looks. A pass at P below 0.95 is reported as "passes, three looks" and needs a repeat with new training seeds before anything is named. If more than one passes, the one with the highest P on `time` is the candidate.
- Reported, not gated: each candidate against aimer v2.

## Confirmation of the probe, declared now

The probe compared v2 + shot-rule with v2 on seeds 20000-20199 without a gate document, so that comparison cannot gate. It is repeated once on seeds never used in this project's measurements, 40000-40199 (rule fly, version 7, the same three v2 models, `measure_v7.py` for v2 and `measure_shot.py` for the pair, mean over the three models, the same bootstrap): **v2 + shot-rule is confirmed as better than aimer v2 when P(better) >= 0.90 on `time` and P on `capture` is not below 0.10.** No training is involved; it is measured after this document is committed.

## Readings, declared now

- **The correction is used**: mean absolute policy action during shots, final model, deterministic, at least 0.10 (of the range 1) in at least two of three models. Below that the network learned to do nothing and the pair is the rule tracker.
- Reported per run, no threshold: training episode length in the first and the last fifth of training, and the captures of the training evaluations by step.

Conclusions, fixed now:

| observed | conclusion |
| --- | --- |
| a candidate passes | a learned correction during the shot improves on the rule tracker; candidate for the next aimer, together with the confirmation above |
| no candidate passes, some candidate is within the baseline (P between 0.10 and 0.90 on `time`) and the correction is not used | the network learned to leave the rule tracker alone; nothing gained |
| no candidate passes and candidates are worse than the baseline (P < 0.10 on `time`) | learning the correction with SAC harms the shot, as fine-tuning did in #103 |
| `shot020` is worse and `shot005` is not | the exploration noise of a large scale is what harms |

The agent's expectation, written so it can be checked: no candidate passes; `shot005` ends within the baseline, `shot020` worse. The rule tracker already follows the fly with a feed-forward of its rate, and #103 found that SAC's critic does not rank actions that differ this little.

Limits known now: one training setup (default SAC, default reward, 500,000 steps); the policy acts on every step and only about one step in six is inside a shot; the scale is a hard bound on what the correction can do.

## Confirmation result

Measured 2026-11-29 (UTC), after this document was committed (4efcf52), on seeds 40000-40199, files in `confirm/` (`truth.csv` is the zero truth for these ids; sha256 of `v2.csv` 08e94fa5..., of `v2-shot-rule.csv` 86882915...).

| | capture | time | misfires / episode | grazes | wall shots |
| --- | --- | --- | --- | --- | --- |
| aimer v2 | 0.815 (0.875, 0.770, 0.800) | 5.126 s | 6.992 | 6.632 | 0.327 |
| v2 + shot-rule | 0.913 (0.940, 0.890, 0.910) | 4.234 s | 5.095 | 4.995 | 0.088 |

Paired bootstrap, 10,000 resamples, seed 42: `time` delta -0.892 s, 95% CI [-1.084, -0.707], P(better) 1.000; miss rate delta -0.098, 95% CI [-0.128, -0.070], P(better) 1.000.

**Confirmed: aimer v2 with the rule tracker turning during the shot is better than aimer v2 under version 7 (rule fly).** It holds for each of the three v2 models. Not measured here: the neural fly, and the beam reaction off.

## Verdict

Measured 2026-11-29 (UTC) on the gate seeds 20000-20199 by the instance's script right after training (9 runs, 500,000 steps each, all finished, no error in the logs; files verified by sha256 after download). Tables from `runs/_ops108/boot.sh`.

**No candidate passes. Nothing is adopted. The aimer to beat stays v2 + shot-rule (0.915 / 4.233 s).**

| | capture (per model) | time | misfires / episode | P(better than v2 + shot-rule) on `time` | on `capture` |
| --- | --- | --- | --- | --- | --- |
| v2 + shot-rule (baseline) | 0.915 (0.920, 0.895, 0.930) | 4.233 s | 4.920 | | |
| `shot005` | 0.925 (0.915, 0.935, 0.925) | 4.255 s | 5.175 | 0.334, delta +0.022 s, 95% CI [-0.080, +0.125] | 0.902 |
| `shot010` | 0.872 (0.870, 0.830, 0.915) | 4.797 s | 7.310 | 0.000, delta +0.563 s, CI [+0.404, +0.724] | 0.000 |
| `shot020` | 0.660 (0.775, 0.570, 0.635) | 6.441 s | 12.990 | 0.000, delta +2.208 s, CI [+1.955, +2.463] | 0.000 |

Per model on `time`, against the pooled baseline and against the same v2 model with the rule tracker alone (P better): `shot005` 0.329 / 0.058, 0.223 / 0.846, 0.807 / 0.085; `shot010` 0.000 / 0.000, 0.000 / 0.000, 0.114 / 0.003; `shot020` 0.000 in all six.

Reported, not gated, against aimer v2 (0.843 / 4.851 s): `shot005` P 1.000 on `time` (-0.596 s) and on `capture`; `shot010` P 0.687 on `time`, 0.956 on `capture`; `shot020` P 0.000 on both. `shot005` beats v2 only because the rule tracker inside it does.

Reading "the correction is used" (`shot_use.py`, files in `use/`, final model, deterministic, the gate seeds): the mean absolute output during shots is 0.488, 0.492, 0.506 for `shot005`; 0.414, 0.441, 0.420 for `shot010`; 0.313, 0.360, 0.342 for `shot020`. All nine are above 0.10, so by the declared rule the correction is used in every candidate. The declared rule did not foresee what this looks like: the signed mean is near zero on both axes (within 0.11), at most 3% of the outputs are at the bound, and 0.5 is the mean absolute value of a uniform draw in [-1, 1]. The networks did not learn to output zero and did not learn a consistent push; the output varies from step to step with about the spread of random noise at scale 0.5%, and shrinks as the scale grows (0.49, 0.42, 0.34) without reaching zero.

Against the conclusions fixed before measuring:

- "no candidate passes and candidates are worse than the baseline -> learning the correction with SAC harms the shot": holds for `shot010` and `shot020`.
- "`shot020` is worse and `shot005` is not -> the exploration noise of a large scale is what harms": the pattern holds, but the final models are deterministic, so what harms at evaluation is the learned output itself, not exploration noise. The conclusion's wording was wrong about the cause; what the data show is that the harm grows with the scale.
- "within the baseline and the correction is not used": `shot005` is within the baseline (P 0.334) but the correction is used by the declared rule, so this row does not apply as written. `shot005` equals the baseline because a correction of 0.5% of the largest rate is too small to matter, not because the network stays silent.
- The agent's expectation (no candidate passes; `shot005` within the baseline, `shot020` worse) matched.

Compared with random corrections of the calibration (other seeds, 30000-30099, so only the size is comparable): at scale 1% random 0.80-0.88, learned 0.83-0.915; at 2% random 0.05-0.07, learned 0.57-0.775. Training made the correction much less harmful than noise of the same bound and never better than no correction.

Other measurements of the same models, no baseline of v2 + shot-rule exists for them, so they say nothing about the gate's question:

- Beam reaction off (`gate/noevade-*.csv`): `shot005` 0.983 / 2.536 s, `shot010` 0.978 / 2.829 s, `shot020` 0.938 / 3.782 s.
- Neural fly, 60 episodes per model (`gate/models/neural-*.csv`): with stimulus 0.994 / 2.871 s, 0.978 / 3.302 s, 0.861 / 4.662 s; without stimulus 0.989 / 2.808 s, 0.961 / 3.273 s, 0.878 / 4.644 s.

Training evaluations (3 episodes each): `shot005` 3/3 at every evaluation in all seeds; `shot010` 1/3 to 3/3 until 75,000 steps, then 3/3 with one 2/3; `shot020` 0/3 to 3/3 throughout. Three-episode evaluations showed `shot010` as recovered; the gate seeds show it 0.56 s slower than the baseline.

Notes on the measurement: `shot_use.py` was run on the local machine and reproduces the instance's capture rates for eight models; `shot020-s2` gives 0.640 against 0.635 on the instance (one episode of 200). Three looks were declared; none passed, so no repeat is needed.

Limits: one training setup (default SAC, 256,256 networks, default reward, 500,000 steps). Not tried: a larger network, a penalty on the correction's size, more critics, CQL, or a method without a critic. The user asked whether 256,256 is too small; that is not answered here.

## Follow-up on `shot005` and capture, declared 2026-11-30 before measuring

Why: on the gate seeds `shot005` caught 0.925 against 0.915 for v2 + shot-rule, P(misses fewer) 0.902. The gate was on `time` and `capture` was looked at after the numbers were in; the difference comes from one of the three models (0.895 -> 0.935; the other two 0.920 -> 0.915 and 0.930 -> 0.925). The user pointed at the higher capture rate and approved this check ("진행해").

- Question: does `shot005` miss fewer flies than v2 + shot-rule on seeds it was never measured on?
- Baseline, frozen: `confirm/v2-shot-rule.csv`, sha256 `86882915c84e9a14460bab5d06063c0732f3b5b113884cee2ade609c01e16b00` (0.913 / 4.234 s, seeds 40000-40199, measured 2026-11-29).
- Candidate: the three final `shot005` models of the gate, unchanged; `measure_v7.py --seed 40000`, 200 episodes each, rule fly, version 7, on the local machine (as the baseline was); seed-by-seed mean of the three; files `confirm/shot005.csv`, `confirm/models/shot005-s{0,1,2}.csv`.
- Rule: **`shot005` misses fewer flies than v2 + shot-rule when P(better) >= 0.90 on `capture`** (paired bootstrap, 10,000 resamples, seed 42, truth `confirm/truth.csv`). `time` is reported. One look.
- Conclusions, fixed now: P >= 0.90 -> the small learned correction helps capture; it is worth a repeat with new training seeds before anything is named. P < 0.90 -> the 0.925 of the gate seeds is not distinguished from the baseline; the verdict stands as written. P <= 0.10 -> the correction costs captures on new seeds.
- The agent's expectation: P below 0.90.

### Result of the follow-up

Measured 2026-11-30 after the declaration was committed (87e8852), `runs/_ops108/confirm2.sh`; baseline hash checked (86882915...); sha256 of `confirm/shot005.csv` 4cdae095....

| | capture (per model) | time | misfires / episode |
| --- | --- | --- | --- |
| v2 + shot-rule | 0.913 (0.940, 0.890, 0.910) | 4.234 s | 5.095 |
| `shot005` | 0.915 (0.930, 0.895, 0.920) | 4.230 s | 5.245 |

Paired bootstrap, 10,000 resamples, seed 42: miss rate delta -0.002, 95% CI [-0.018, +0.017], P(better) 0.559; `time` delta -0.004 s, CI [-0.113, +0.111], P 0.532. Per model on `capture`, against the same v2 model with the rule tracker alone: P 0.209, 0.617, 0.757.

**P 0.559 < 0.90: `shot005` is not distinguished from v2 + shot-rule on new seeds. The 0.925 of the gate seeds was not a gain. The verdict stands as written.** The agent's expectation (P below 0.90) matched. The model that looked better on the gate seeds (seed 1, 0.895 -> 0.935) is level here (0.890 -> 0.895).
