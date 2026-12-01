# Gate — position-error training of the network after firing: longer, and several values of gamma

Written 2026-11-30, before any of these runs is trained. Follows `gate-takeover.md`, whose Verdict left this open: the network trained on the position error of its own steps with gamma 0 caught 0.815 of the flies after 300,000 steps (`focus15-g0`), with gamma 0.9 it caught 0.047, and the 512,512,512 network was still improving when training ended. The user chose this follow-up: "1번 진행해. 더 길게 학습하고 gamma도 여러 개로".

## What is trained

Unchanged from the focus candidates of `gate-takeover.md`: aimer v2 (`accel-pen-rule`, fixed) aims before firing, the rule fires, the rule tracker turns during the first 3 steps of a shot, and from 3 steps after the firing step for 15 steps (window `3,15`) the network's output is the turn. `--shot-focus`: the learner sees only those steps; the reward of a step is minus the log-scale distance to the beam right after it (-1 when the fly is not visible) and nothing else. SAC from scratch. Only the training length, gamma and (one candidate) the network size change.

| candidate | steps | `--gamma` | network |
| --- | --- | --- | --- |
| `long15-g0` | 1,000,000 | 0 | 256,256 |
| `long15-g3` | 1,000,000 | 0.3 | 256,256 |
| `long15-g5` | 1,000,000 | 0.5 | 256,256 |
| `long15-g7` | 1,000,000 | 0.7 | 256,256 |
| `long15-g9` | 1,000,000 | 0.9 | 256,256 |
| `long15-g0-n512` | 1,000,000 | 0 | `--net 512,512,512` |

Three training seeds each (0, 1, 2; the v2 model of the same seed before firing), 18 runs. Command: `--algo sac --steps 1000000 --eval-every 50000 --eval-episodes 10 --device cpu --shot-base <v2 run of seed k> --shot-takeover 3,15 --shot-focus --gamma <g> --seed <k>` (`--net 512,512,512` for the last). **The final model is used.** The checkpoints saved at each evaluation are not measured on the gate seeds.

Only the window `3,15` is trained: it was the best window of the earlier set, `0,18` was level with it, and `3,5` was lower. `long15-g9` repeats `focus15-g9` at 3.3 times the length, to see whether length alone repairs gamma 0.9.

## Baseline, frozen

**v2 + flee-rule** (the rule tracker in the same window): `gate/v2-flee-rule.csv`, sha256 `f681391a4d680e00952f4e48264ee08cb9fd8948ecfa05449485260d11e3aded`, 0.960 / 3.732 s on the gate seeds. Not regenerated.

Reference files, not regenerated: `gate/focus15-g0.csv` (0.815 / 4.971 s), `gate/focus15-g9.csv` (0.047), `gate/focus15-g0-n512.csv` (0.390 / 8.037 s), aimer v2 (0.843 / 4.851 s, file and hash as in `gate.md`).

## Metric, data, gate

As in `gate-takeover.md`: seeds 20000-20199, rule fly, version 7, `measure_v7.py`, `time` (10 s when not captured) and `capture`, mean over the three models, paired bootstrap with `--metric mae --lower-is-better`, 10,000 resamples, seed 42.

- A candidate passes when P(better than v2 + flee-rule) >= 0.90 on `time`.
- Exclusions: P < 0.10 on `capture` against the baseline -> not adopted; a model with P < 0.50 on `time` against the pooled baseline -> undecided; a missing seed is a failed run.
- Six looks here, after nine in `gate-takeover.md` on the same seeds. A pass below P 0.995 needs a repeat with new training seeds and on unused measurement seeds before anything is named. If more than one passes, the one with the highest P on `time`.
- Reported, not gated: each candidate against aimer v2; beam reaction off; neural fly (60 episodes, with and without stimulus).

## The two questions, and how each is read (declared now)

**Does longer training help?** Paired bootstrap on the gate seeds, `time`:

- `long15-g0` against `focus15-g0`; `long15-g9` against `focus15-g9`; `long15-g0-n512` against `focus15-g0-n512`.
- P >= 0.90 -> longer training helped that setting. P <= 0.10 -> it hurt. Between -> no difference shown.
- The training evaluations (10 episodes every 50,000 steps, evaluation seed 10000) give the curve: where capture stops rising.

**Does a gamma between 0 and 0.9 help?** Each of `long15-g3`, `long15-g5`, `long15-g7`, `long15-g9` against `long15-g0`, `time`, same rule (P >= 0.90 better, <= 0.10 worse). The shape over the five values is reported as it comes out; no value is selected by this comparison for anything but a repeat run.

**Network size:** `long15-g0-n512` against `long15-g0`, same rule.

Conclusions, fixed now:

| observed | conclusion |
| --- | --- |
| a candidate passes | a network alone, trained on the position error, aims at the fleeing fly better than the rule tracker; repeat with new seeds, then candidate for the next aimer |
| the best candidate is within the baseline (P between 0.10 and 0.90 on `time`) | the network reached the rule tracker; nothing adopted, a result in itself |
| longer helped, but every candidate is still below the baseline | more of the same training closes part of the gap; report how much is left and whether the curve is still rising |
| longer did not help `long15-g0` (P < 0.90 against `focus15-g0`) | the gamma-0 training had already converged at 300,000 steps; the remaining gap is not a matter of training length |
| capture falls steadily as gamma rises | looking ahead hurts under this reward, as at 0.9 before |
| some gamma above 0 beats gamma 0 | a short look ahead helps against the flight |

The agent's expectation, written so it can be checked: `long15-g0` is better than `focus15-g0` (capture 0.85 to 0.92) and does not pass; `long15-g3` is level with `long15-g0`; capture falls from 0.5 on and `long15-g9` stays below 0.5; `long15-g0-n512` ends above 0.7 and not above `long15-g0`.

## Limits known now

One window, one reward shape, one training length per setting (the curve comes from 10-episode evaluations, not from gate measurements), three seeds, v2 before firing not retrained. With gamma above 0 the critic's target crosses the gap between two windows, because the learner's next step after the last step of a window is the first step of the next window. Not in this set: the error plus a capture bonus, a start from an imitation of the rule tracker, other windows, a critic-free method.

## Verdict

### The five 256,256 candidates (gamma 0 to 0.9, 1,000,000 steps)

Measured 2026-11-30 on the gate seeds by the instance's script after each training (15 runs, all DONE, no error in the logs). The pooled files were built on the instance before the three 512 runs ended (`runs/_ops108/early4.sh`, archive and file hashes checked after download); the final fetch must reproduce the same files. Numbers from `runs/_ops108/boot2.sh` and `runs/_ops108/boot4.sh`.

**No candidate passes. Nothing is adopted. The best aimer stays v2 + flee-rule (0.960 / 3.732 s).**

| candidate | gamma | capture (per model) | time | P(better than v2 + flee-rule) on `time` | P(better than `long15-g0`) on `time` | beam reaction off |
| --- | --- | --- | --- | --- | --- | --- |
| v2 + flee-rule | | 0.960 | 3.732 s | baseline | | |
| `focus15-g0` (300,000 steps) | 0 | 0.815 | 4.971 s | 0.000 | | 0.967 / 2.876 s |
| `long15-g0` | 0 | 0.852 (0.795, 0.875, 0.885) | 4.860 s | 0.000 | | 0.973 / 2.720 s |
| `long15-g3` | 0.3 | 0.740 (0.745, 0.755, 0.720) | 5.778 s | 0.000 | 0.000 | 0.962 / 3.025 s |
| `long15-g5` | 0.5 | 0.768 (0.735, 0.805, 0.765) | 5.555 s | 0.000 | 0.000 | 0.970 / 2.879 s |
| `long15-g7` | 0.7 | 0.698 (0.640, 0.735, 0.720) | 6.406 s | 0.000 | 0.000 | 0.975 / 2.944 s |
| `long15-g9` | 0.9 | 0.237 (0.440, 0.240, 0.030) | 8.933 s | 0.000 | 0.000 | 0.725 / 5.695 s |

P on `capture` against the baseline is 0.000 for all five; every single model has P 0.000 on `time` against the pooled baseline. Against aimer v2 (0.843 / 4.851 s), reported: `long15-g0` P 0.470 on `time` (+0.009 s, 95% CI [-0.255, +0.279]) and 0.651 on `capture`, level with v2; the other four P 0.000.

**Does longer training help?**

- `long15-g0` against `focus15-g0`: P 0.866 on `time` (-0.111 s, 95% CI [-0.309, +0.085]), below 0.90 -> by the rule fixed above, **no difference shown on `time`**. On `capture` P 0.996 (0.815 -> 0.852, +0.037, 95% CI [+0.008, +0.065]). Conclusion row: "the gamma-0 training had already converged at 300,000 steps; the remaining gap is not a matter of training length". The training evaluations agree: 9, 9, 9 of 10 at 250,000 steps and 9, 9, 8 of 10 at 1,000,000, without a rise in between.
- `long15-g9` against `focus15-g9`: P 1.000 on `time` (0.047 -> 0.237) -> longer training helped gamma 0.9, which started catching only after 500,000 steps and is far from the others; its models differ widely (0.440, 0.240, 0.030).

**Does a gamma between 0 and 0.9 help?** No. Each of 0.3, 0.5, 0.7, 0.9 is worse than gamma 0 with P 0.000 on `time` and on `capture`. The order is not strictly monotone (0.3: 0.740, 0.5: 0.768), but every value above 0 is lower than 0 and 0.9 is far lower. Conclusion row: "looking ahead hurts under this reward".

With the beam reaction off the candidates with gamma up to 0.7 are level (0.962 to 0.975): the loss from a larger gamma appears when the fly flees.

The agent's expectation: `long15-g0` at 0.85 to 0.92 and not passing, matched (0.852); `long15-g9` below 0.5, matched; "`long15-g3` level with `long15-g0`" was wrong (0.740 against 0.852).

### `long15-g0-n512` (512,512,512, gamma 0, 1,000,000 steps)

Measured 2026-12-01 on the gate seeds by the instance's script (3 runs, all DONE, no error in the logs). `runs/_ops108/fetch4.sh` printed FETCHED (sha256 of the archives, 18 models, 72 outputs, gate hashes) and CKPT COMPLETE; the gate files of the five 256,256 candidates came out identical to the ones fetched early (`git status` showed no change in them).

**Does not pass.** Capture 0.668 (0.745, 0.650, 0.610), time 6.498 s. P(better than v2 + flee-rule) 0.000 on `time` and on `capture`; each model P 0.000. Beam reaction off: 0.873 / 4.878 s.

- Against `focus15-g0-n512` (300,000 steps, 0.390 / 8.037 s): P 1.000 on `time` -> **longer training helped the 512 network**.
- Against `long15-g0` (256,256, 0.852 / 4.860 s): P 0.000 on `time` and on `capture` -> **the larger network is worse at the same 1,000,000 steps**. Against aimer v2: P 0.000.
- Training evaluations (10 episodes): first captures at 200,000 steps, 8 to 10 of 10 around 500,000 to 700,000, 5 to 9 from 750,000 on, 6, 7, 7 at the end. No rise after 500,000 steps, so "not trained to convergence" no longer explains the gap to 256,256.
- With the beam reaction off it is also below the 256,256 candidates (0.873 against 0.973), so the larger network tracks less precisely in general, not only during the flight.

The agent's expectation "ends above 0.7 and not above `long15-g0`": the first half was wrong (0.668), the second matched.

### Summary of this gate

Position-error training of the network after firing, with what was varied here: gamma 0 with the 256,256 network is the best setting and it had converged by about 300,000 steps (0.815 -> 0.852 capture, time not shown to differ). It is level with aimer v2 alone and 0.11 capture / 1.1 s behind the rule tracker in the same window. A larger gamma, a longer run and a larger network do not close that gap. What is left untried from the list in `gate-takeover.md`: the error plus a capture bonus, a start from an imitation of the rule tracker, a critic-free method, an observation that tells the network the fly is fleeing (the window step or the time since the beam touched it).

Limits: one window, one reward shape, three seeds per setting, `shot_use.py` not run on these models, checkpoints not measured on the gate seeds (they are in `runs/_download108l/ckpt108l.tgz`, gitignored).
