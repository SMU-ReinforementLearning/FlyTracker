# Gate — a network that alone aims at the fleeing fly, on top of aimer v2, under version 7

Written 2026-11-30, before any training of these candidates.

Why: `gate.md` measured a correction of at most 2% added to the rule tracker during the shot. The user said that was not what they had asked for: "내가 해보라 한 건 레이져 맞고 0.06초 지나서 날뛰기 시작한 시점부터를 조준하는 네트워크였잖아", and for the start of the window: "발사하고 3 스텝 부터 세면 되지 않아?". The agent had narrowed the proposal on its own guess that a network alone would never experience a capture; that guess is tested here instead of assumed.

## What is trained

Aimer v2 aims and the rule fires, as always. During a shot the rule tracker turns (v2 + shot-rule). **From 3 steps (0.06 s) after the step that fires, the network's two outputs are the turn itself** (rate action in [-1, 1], no rule tracker mixed in), while the fly is visible (`flytracker.wrappers.Takeover`, `--shot-takeover START,STEPS`). A firing inside the window extends it. The rule fly startles 0.06 s after a firing beam touches it and flees for 0.3 s at 1.6 times its speed; the rule fires when the beam is estimated to be on the fly, so "3 steps after firing" is the start of the flight in the usual case. The aimer cannot observe the startle itself.

The user did not say when the network hands the aim back, so both ends are candidates:

| candidate | window | what it covers |
| --- | --- | --- |
| `take5` | `3,5`: steps 3-7 after firing | the rest of that shot (a shot is 8 steps) |
| `take15` | `3,15`: steps 3-17 after firing | the 0.3 s of the flight, including re-aiming after the shot |

Three training seeds each (0, 1, 2; the model of seed k sits on the v2 model of seed k). Command: `--algo sac --steps 1000000 --eval-every 50000 --eval-episodes 3 --device cpu --shot-base <v2 run of seed k> --shot-takeover <window> --seed <k>`, everything else the default of `scripts/train.py` (SAC of SB3 2.9.2 from scratch, networks 256,256, default reward, rule fly). The final model is used.

## Where training starts (measured before this document, seeds 30000-30099, `measure_takeover.py`, three v2 models)

| the window is filled with | `3,5` | `3,15` |
| --- | --- | --- |
| no turn (zero) | 0.00, 0.00, 0.00 | 0.00, 0.00, 0.00 |
| uniform noise | 0.00, 0.00, 0.00 | 0.00, 0.00, 0.00 |
| the rule tracker | 0.92, 0.93, 0.96 | 0.93, 0.98, 1.00 |

An untrained network catches nothing, so SAC has to learn to track from the dense reward before it sees a capture. With the rule tracker in the window `3,5` is v2 + shot-rule again (same numbers as the calibration of `gate.md`), and `3,15` is a new untrained combination that looked better, see the next section.

## Baselines, frozen

- **v2 + shot-rule**: `gate/v2-shot-rule.csv`, sha256 `6605bfcfa0ff4bce8fc6ed4e2e1d6ade8f0e268cb3fea2469a1c5dc25831d7bf` (0.915 / 4.233 s). Baseline of `take5`.
- **v2 + flee-rule** (new): the rule tracker turns during the shot and through the window `3,15`. `gate/v2-flee-rule.csv`, sha256 `f681391a4d680e00952f4e48264ee08cb9fd8948ecfa05449485260d11e3aded`, measured 2026-11-30 on the gate seeds with `measure_takeover.py --takeover 3,15 --policy rule`: **0.960 / 3.732 s** (models 0.935 / 3.881, 0.970 / 3.730, 0.975 / 3.585). Baseline of `take15`.
- Aimer v2 (reported): 0.843 / 4.851 s, file and hash as in `gate.md`.

## Confirmation of v2 + flee-rule, declared now

v2 + flee-rule was noticed in the table above and then measured on the gate seeds, so its lead over v2 + shot-rule there (0.960 against 0.915) is a look after the fact. It is measured once on seeds never used, **50000-50199**: both combinations, the three v2 models, mean over the models, paired bootstrap (10,000 resamples, seed 42). **v2 + flee-rule is confirmed as better than v2 + shot-rule when P(better) >= 0.90 on `time` and P on `capture` is not below 0.10.** No training is involved. Files in `confirm-flee/`.

## Metric, data, gate

As in `gate.md`: seeds 20000-20199, `measure_v7.py`, `time` (10 s when not captured) and `capture`, mean over the three models, paired bootstrap with `--metric mae --lower-is-better`, 10,000 resamples, seed 42.

- `take5` passes when P(better than v2 + shot-rule) >= 0.90 on `time`; `take15` passes when P(better than v2 + flee-rule) >= 0.90 on `time`.
- Exclusions: P < 0.10 on `capture` against the same baseline -> not adopted; a model with P < 0.50 on `time` against the pooled baseline -> undecided; a missing seed is a failed run.
- Two looks. A pass below P 0.975 needs a repeat with new training seeds before anything is named.
- Reported, not gated: each candidate against aimer v2 and against the other baseline; beam reaction off; neural fly (60 episodes).

## Readings, declared now

- **It experiences captures**: captures in the training evaluations (3 episodes every 50,000 steps) and the training episode length by fifth of training. A candidate whose evaluations never show a capture "did not start".
- **What it outputs**: `shot_use.py` on the final models (mean absolute and signed output in the window).

Conclusions, fixed now:

| observed | conclusion |
| --- | --- |
| a candidate passes | a network alone aims at the fleeing fly better than the rule tracker does; candidate for the next aimer |
| a candidate is within its baseline (P between 0.10 and 0.90 on `time`) | SAC learned from scratch to track about as well as the rule in that window; a result in itself, nothing adopted |
| a candidate catches (capture > 0.5) but is worse than its baseline | it learned to track, less precisely than the rule |
| a candidate catches little or nothing (capture <= 0.5) | SAC from scratch did not learn the precise tracking a capture needs in 1,000,000 steps; the next thing to try is to start the network from the rule tracker (imitation) and then train |

The agent's expectation, written so it can be checked: neither passes; both end at capture <= 0.5.

Limits known now: one setup (default SAC, 256,256, default reward, 1,000,000 steps, from scratch); the policy acts on every step and only the window's steps use its output, so most of the replay buffer holds actions that had no effect; the observation does not say whether the window is open.

## Candidates added 2026-11-30, before any of them is trained

Why: at 250,000 of 1,000,000 steps the six runs above had not caught a fly in any training evaluation (0/3 at every evaluation; mean return flat after 50,000 steps). The user proposed: "발사시점부터는, 포획이 아니라, 그냥 초파리 위치 오차로 학습해도 되지 않아?". The default reward already has a position-error term, but it is paid on all 500 steps of an episode while the network's output is used on 5 to 15 steps per shot, and the critic has to predict the return to the end of the episode.

`--shot-focus` (`flytracker.wrappers.ShotFocus`, training environment only): the learner sees only the steps on which its output is the turn; between them the environment runs on with v2 and the rule. The reward of a step is the position error right after it and nothing else: minus the log-scale distance to the beam (0 on the beam, about 0.1 at the capture radius, 1 at 1 m) when the fly is visible, -1 when it is not. No capture reward, no time, action-change or lost terms. Evaluations and all measurements use the plain environment, as for the other candidates.

| candidate | window | `--gamma` | baseline |
| --- | --- | --- | --- |
| `focus5-g0` | `3,5` | 0 | v2 + shot-rule |
| `focus5-g9` | `3,5` | 0.9 | v2 + shot-rule |
| `focus15-g0` | `3,15` | 0 | v2 + flee-rule |
| `focus15-g9` | `3,15` | 0.9 | v2 + flee-rule |

With gamma 0 the critic learns only the error right after an action; with 0.9 it also weighs the next few steps of the window (and, across the gap between two windows, the first steps of the next one). Three seeds each. Command: `--algo sac --steps 300000 --eval-every 25000 --eval-episodes 3 --device cpu --shot-base <v2 run of seed k> --shot-takeover <window> --shot-focus --gamma <g> --seed <k>`. 300,000 learner steps are 300,000 window steps, about what the 1,000,000-step runs above hold. The final model is used.

Gate, exclusions, readings and the table of conclusions are those above, each candidate against the baseline of its window. This makes six looks in this document; a pass below P 0.99 needs a repeat with new training seeds before anything is named. If more than one candidate of a window passes, the one with the highest P on `time`.

A 15,000-step smoke run of `focus15-g0` on the local machine (not a gate run, model discarded) caught 0/5 in each of its evaluations; it only showed that the option runs.

The agent's expectation: the focus candidates catch flies where the plain ones do not (capture above 0.3 for at least one of the four), and none passes its baseline.

## Second set of added candidates, 2026-11-30, before any focus candidate is trained

Why: the user, while the first focus candidates were being prepared: "탐지 이후라면 초파리의 위치와 속도 등 알 수 있는 게 있으니, 발사 전 조준(평시)과 발사 후(비상시) 조준 모델을 나누어 학습하는 걸 진행해봐. 다양한 조합으로". The split is the one above: aimer v2 is the model before firing and stays fixed, the network is the model after firing; its observation already holds the fly's position on the image, distance and angular rate. More combinations of the model after firing are added. Earlier the user also asked whether 256,256 is too small.

| candidate | window | `--gamma` | network | baseline |
| --- | --- | --- | --- | --- |
| `focus18-g0` | `0,18`: from the firing step itself, through the flight | 0 | 256,256 | v2 + flee-rule |
| `focus18-g9` | `0,18` | 0.9 | 256,256 | v2 + flee-rule |
| `focus15-g0-n512` | `3,15` | 0 | `--net 512,512,512` | v2 + flee-rule |

With the window `0,18` the rule tracker is not used at all: v2 aims until the rule fires, then the network aims for 18 steps. v2 + flee-rule is the same span with the rule tracker in it (steps 0-2 of the shot by v2 + shot-rule, steps 3-17 by the window), so it is the baseline. Three seeds each, the command of the focus candidates. Gate, exclusions, readings and conclusions as above. This makes nine looks in this document; a pass below P 0.995 needs a repeat with new training seeds.

Not in this set, named so the choice is visible: retraining the model before firing (v2 stays as it is), a capture bonus on top of the error, other window lengths, imitation of the rule tracker as a start.

## Confirmation result

Measured 2026-11-30 after this document was committed (cd8eeec), `runs/_ops108/confirm3.sh`, seeds 50000-50199, files in `confirm-flee/` (sha256 of `v2-shot-rule.csv` e8ec1c7f..., of `v2-flee-rule.csv` feb49edf...).

| | capture (per model) | time | misfires / episode |
| --- | --- | --- | --- |
| v2 + shot-rule | 0.912 (0.875, 0.910, 0.950) | 4.422 s | 5.307 |
| v2 + flee-rule | 0.945 (0.900, 0.955, 0.980) | 3.941 s | 5.348 |

Paired bootstrap, 10,000 resamples, seed 42: `time` delta -0.481 s, 95% CI [-0.644, -0.323], P(better) 1.000; miss rate delta -0.033, CI [-0.055, -0.012], P 0.998. Per model on `time`: P 1.000 for each of the three.

**Confirmed: letting the rule tracker keep the aim from 3 steps after firing for 15 steps, on top of v2 + shot-rule, is better than v2 + shot-rule under version 7 (rule fly).** No training is involved. Not measured: the neural fly, the beam reaction off, other window lengths (15 was the only length tried; it was not tuned).

## Verdict

### Plain candidates `take5`, `take15` (default reward, 1,000,000 steps)

Measured 2026-11-30 on the gate seeds by the instance's script after training (6 runs, all finished, no error in the logs; files verified by sha256 after download). Numbers from `runs/_ops108/boot2.sh take5:v2-shot-rule take15:v2-flee-rule`.

**Neither passes; both caught nothing.** `take5`: capture 0.000 in each of the three models (600 episodes), 20.3 misfires per episode; P(better than v2 + shot-rule) 0.000 on `time` and on `capture`. `take15`: capture 0.000 in each model, 15.4 misfires per episode; P(better than v2 + flee-rule) 0.000 on both. With the beam reaction off they also catch nothing (0.000 in all six models). Every training evaluation of every run was 0/3 from the first to the last step; the mean evaluation return rose in the first 50,000 steps (about -35 to -28 for `take15`, -28 to -26 for `take5`) and stayed there.

Reading "it experiences captures": no. Both candidates "did not start". Conclusion by the table fixed above: **SAC from scratch with the default reward did not learn the precise tracking a capture needs in 1,000,000 steps.** The agent's expectation (capture <= 0.5 for both) matched; the result is at the floor, not merely below 0.5.

### Focus candidates

(not measured yet)
