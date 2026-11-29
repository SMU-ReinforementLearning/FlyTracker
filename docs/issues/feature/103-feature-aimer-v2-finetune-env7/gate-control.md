# Gate — is the fine-tuning procedure itself at fault? (control in version 6, and a longer critic-only phase)

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-29 (UTC), before any model of this gate was trained. Sixth gate document of this issue (`gate.md`: no verdict; `gate-gamma.md`, `gate-mean.md`, `gate-noise.md`, `gate-lr.md`: all rejected).

Why: 30 fine-tuning runs under version 7 are all worse than aimer v2 (0.843 / 4.851 s). The user asked whether that conclusion comes from a wrong setup ("너가 뭔 실험조건 설정을 잘못해서 나온 결론으로 안된다고만 하고 있는 거 아니야?") and ordered this run ("커밋하고 다 진행해봐"). Two things were never checked:

1. The same procedure (`--init-from`, 50,000 buffer-only steps, 50,000 critic-only steps, then normal SAC) has never been run in v2's own environment. If v2 loses captures there too, the procedure breaks a working aimer and the 30 runs say nothing about version 7.
2. When the actor is released at step 100,000, the critic's value of v2's own actions near the fly is 3.4 to 4.8 below the return v2 gets without sampling noise, while the gains it promises for moving are 0.01 to 0.07 (`gate-lr.md`, `departure.py`). The 50,000 critic-only steps were never checked to be enough. Caveat known now: the critic is fitted on data collected with sampling noise, so part of that gap can be a correct value of the noisy policy.

Numbers known when this was written: v2 with the beam reaction off 0.982 / 2.611 s (200 seeds, #101's diagnosis, quoted in `gate-gamma.md`); `mean-ft-c` 0.407 / 7.757 s under version 7. A 1,600-step smoke run checked `--no-beam-reaction` (config records `evade_laser: false`; `measure_v7.py --no-beam-reaction` equals `measure_noevade.py` on 20 episodes). No training run with it existed.

## Questions

- **Control (not a gate):** does aimer v2 keep capturing when it is fine-tuned by this procedure in version 6?
- **Gate:** does `crit-ft` catch the fly faster than aimer v2 under version 7?

## Baselines

- Version 7: aimer v2, `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567`. Truth `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv`, sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.
- Beam reaction off: the three v2 source models measured by `measure_noevade.py` on the same instance, pooled (`gate-control/v2-noevade.csv`). No per-seed file of that measurement is in the repo, so it is produced in this run; its pooled capture and time must equal 0.982 and 2.611 to three decimals, otherwise the version-6 comparison is void. Its sha256 goes in the Verdict.

## Candidates

Training seeds 0, 1, 2; source models and sha256 as in `gate-gamma.md`. Common: `--algo sac --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --eval-every 25000 --init-from <v2 run of seed k> --init-warmup 50000 --seed <k>`. The final model is used.

| name | environment | rest of the command | what it is |
| --- | --- | --- | --- |
| `v6-ft-mean` | `--no-beam-reaction` | `--critic-target mean --init-critic-steps 50000 --steps 500000` | exactly `mean-ft-c` in version 6 |
| `v6-ft-min` | `--no-beam-reaction` | `--init-critic-steps 50000 --steps 500000` | the same with SB3's default critic target (as v2 was trained) |
| `crit-ft` | version 7 | `--critic-target mean --init-critic-steps 250000 --steps 700000` | `mean-ft-c` with a five times longer critic-only phase; the actor still gets 400,000 steps |

## Metric

As in `gate-gamma.md` (per evaluation seed `time`, 10 s when not captured, `capture`, `misfires`, `grazes`, `wall_shots`; mean over the three models; `mae` against the truth; 10,000 resamples, seed 42; deterministic policies). The version-6 candidates are measured with the beam reaction off (`measure_noevade.py`); every candidate is also measured under version 7 and against the neural fly, reported only.

## Data

Evaluation seeds 20000-20199, N = 200, rule fly. Training evaluations use seeds from 10000 (for the version-6 candidates the evaluation environment also has the beam reaction off). Neural fly, seeds 20000-20059: reported.

## Reading of the control, declared now

On capture with the beam reaction off (v2: 0.982), per condition:

- **The procedure keeps the aimer**: pooled capture at least 0.93 and at least two of three models at least 0.90.
- **The procedure breaks the aimer**: pooled capture at most 0.80, or at least two of three models below 0.80.
- Anything between: **the procedure degrades the aimer**.
- Reported next to it: paired bootstrap of each condition against `v2-noevade.csv` on `time` and `capture` (P at least 0.90 on `time` would mean fine-tuning improved v2 in its own environment), training evaluations by step, last-fifth training episode length, `departure.py` at 125,000 and at the end.

Consequences, fixed now:

- Both conditions break or degrade: the procedure is at fault. The rejects of `gate.md` to `gate-lr.md` stay as measurements, but "fine-tuning v2 under version 7 does not work" is withdrawn as a conclusion about version 7; the next work is the procedure.
- Both keep the aimer: the procedure is sound in v2's own environment, and the loss under version 7 comes from what version 7 changes.
- `v6-ft-min` keeps and `v6-ft-mean` does not (or the reverse): the critic target is part of the fault; say which.
- The control cannot show that the procedure is good at improving a model, only whether it destroys one.

## Gate for `crit-ft`

- Adopt when P(better than v2) >= `0.90` by paired bootstrap on `time` under version 7. One candidate, one look.
- Exclusions as in `gate-lr.md`: P(misses fewer flies than v2) < 0.10 on `capture` -> not adopted; any model with P(better than pooled v2) < 0.50 on `time` -> undecided; a missing seed or fewer than three final models is a failed run.
- Reading, not a gate: **survives the release** = training evaluation at step 325,000 has at least 2 of 3 captures in at least two of three runs (`mean-ft-c` and the 20 other default-rate runs: 0 of 3 at the first evaluation after release). **Keeps capturing** as in `gate-gamma.md`. "A longer critic-only phase helps" is supported when it survives and keeps capturing; not supported when at most one run has any capture at 325,000. Reported: `departure.py` with reference step 300,000 (critic error on v2's actions at release, promised gain and action change at 325,000 and at the end), and `crit-ft` against `mean-ft-c` on `time` and `capture`.

## Verdict

Measured 2026-11-29 (UTC) on vast.ai instance 63178740 (bundle of commit 0fd5f50), nine runs, none failed, all 36 measurement outputs present; the instance was destroyed after the hashes matched. Files in `gate-control/` (7 pooled, 21 per model).

**Decision: the control finds a fault in the setup. `--critic-target mean` breaks aimer v2 in its own environment; the same procedure with SB3's default critic target keeps it. `crit-ft` is rejected.**

### Baseline check

`gate-control/v2-noevade.csv`, sha256 `de0ab4a95b91e24e504771a1e5134910b8f3a656483a015dd2cc3f88416a2ae1`: capture 0.982, time 2.611 s. Equal to the quoted 0.982 / 2.611, so the version-6 comparison is valid. Per source model: 0.965 / 2.851, 0.990 / 2.574, 0.990 / 2.409.

### Control, beam reaction off (200 seeds, v2: 0.982 / 2.611 s)

| condition | pooled capture / time | models (seed 0, 1, 2) capture | declared reading | P(better than v2) time | capture |
| --- | --- | --- | --- | --- | --- |
| `v6-ft-min` | 0.973 / 2.683 | 0.955, 0.975, 0.990 | **keeps the aimer** | 0.111 | 0.098 |
| `v6-ft-mean` | 0.345 / 7.342 | 0.040, 0.000, 0.995 | **breaks the aimer** | 0.000 | 0.000 |

Per model on `time` against pooled v2: `v6-ft-min` 2.782 (P 0.068), 2.957 (0.001), 2.311 (1.000); `v6-ft-mean` 9.820 (0.000), 10.000 (0.000), 2.205 (1.000).

Declared consequence that applies: "`v6-ft-min` keeps and `v6-ft-mean` does not: the critic target is part of the fault." The part is `--critic-target mean`. It was introduced in `gate-mean.md` and switched on in all 18 fine-tuning runs of `gate-mean.md` (`mean-ft-c`), `gate-noise.md` and `gate-lr.md`, and in `crit-ft`. Those rejects stay as measurements, but they cannot be read as "version 7 makes fine-tuning fail": the same option destroys v2 where nothing else changed. The runs of `gate.md` and `gate-gamma.md` used the default target and are not covered by this finding (see the correction at the end: `g99-ft` is the default-target run under version 7).

What the control does not show: that the procedure improves a model. `v6-ft-min` is not better than v2 in v2's environment (P 0.111 on time), as expected for a model already trained there.

### Training evaluations (captures of 3) and episode length

| run | 100k | 125k | 150k | 175k | 200k | 250k | 300k | 350k | 400k | 450k | 500k | last-fifth episode length |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `v6-ft-min` s0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 139 |
| `v6-ft-min` s1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 156 |
| `v6-ft-min` s2 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 124 |
| `v6-ft-mean` s0 | 3 | 2 | 0 | 3 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 500 |
| `v6-ft-mean` s1 | 3 | 3 | 3 | 0 | 1 | 2 | 1 | 3 | 3 | 0 | 0 | 450 |
| `v6-ft-mean` s2 | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 3 | 3 | 2 | 3 | 174 |

`v6-ft-min`: 62 of 63 evaluations are 3 of 3. `crit-ft` (actor released at 300,000): 3 of 3 at every evaluation up to 300,000 in all three runs, then 0 of 3 at 325,000 in all three; seed 0 stays at 0 to the end, seed 1 has one capture (675,000), seed 2 comes back partly (650k 3, 675k 3, 700k 2). Last-fifth episode length 500, 500, 469.

### `departure.py` (20 episodes; `d_act` = mean action change from the reference actor, `q_ref_err` = critic value of the reference actor's actions minus its measured return, band "near")

| run | `q_ref_err` at release | `d_act` near, +25k | `d_act` near, end | `q_ref_err` near, end | capture at +25k / end |
| --- | --- | --- | --- | --- | --- |
| `v6-ft-min` s0, s1, s2 | -2.58, -5.93, -3.36 | 0.042, 0.075, 0.037 | 0.041, 0.088, 0.026 | -2.42, -5.53, -2.55 | 0.9, 1.0, 0.9 / 0.8, 1.0, 1.0 |
| `v6-ft-mean` s0, s1, s2 | -1.02, -2.97, -1.51 | 0.125, 0.099, 0.560 | 0.459, 0.744, 0.041 | -0.92, +4.04, -1.51 | 0.8, 0.8, 0.1 / 0.0, 0.0, 1.0 |
| `crit-ft` s0, s1, s2 | -3.18, -5.22, -4.30 | 0.285, 0.556, 0.317 | 0.481, 0.223, 0.117 | -0.45, -4.68, -3.81 | 0.0, 0.0, 0.0 / 0.1, 0.0, 0.3 |

The environment of each run is built from its own config, so the version-6 runs were probed with the beam reaction off.

### Gate for `crit-ft` (version 7)

| | pooled capture / time | models capture | P(better than v2) time | capture |
| --- | --- | --- | --- | --- |
| `crit-ft` | 0.195 / 9.008 | 0.005, 0.040, 0.540 | 0.000 | 0.000 |

- **Rejected**: P 0.000 on `time` (threshold 0.90). Exclusions: capture P 0.000 (fires); every model P 0.000 on time against pooled v2.
- Survives the release: no (0 of 3 at 325,000 in all three runs). Keeps capturing: no (final evaluation 0, 0, 2; last-fifth length 500, 500, 469). "A longer critic-only phase helps": **not supported** by the declared rule (no run has any capture at 325,000).
- Against `mean-ft-c` (0.407 / 7.757): worse, P 0.000 on time and on capture.
- Reported: misfires 5.363 (v2 6.205), grazes 4.542 (5.928), wall shots 0.765 (0.252).
- This candidate carries `--critic-target mean`, the option the control found at fault, so its reject does not test "a longer critic-only phase" on its own.

### Reported only: the candidates under version 7 (rule fly, 200 seeds; v2 0.843 / 4.851 s)

| condition | pooled capture / time | models capture / time | P(better than v2) time, pooled |
| --- | --- | --- | --- |
| `v6-ft-min` | 0.780 / 5.291 | 0.845 / 4.728, 0.585 / 6.958, 0.910 / 4.186 | 0.000 |
| `v6-ft-mean` | 0.323 / 7.905 | 0.005 / 9.963, 0.000 / 10.000, 0.965 / 3.751 | 0.000 |
| `crit-ft` with reaction off | 0.547 / 6.604 | 0.115, 0.580, 0.945 (capture) | - |

Neural-fly outputs exist in `runs/_download103c/measure/out/` and were not summarised.

### Post hoc (not declared before the run; do not use as a gate result)

- Two single models trained without the beam reaction beat pooled v2 under version 7 on time: `v6-ft-mean-s2` 0.965 / 3.751 s and `v6-ft-min-s2` 0.910 / 4.186 s (P 1.000 each against pooled v2). They are single models picked after looking; the pooled conditions are worse than v2. v2's own three models were not compared one by one here, so the gain may be seed 2's source model.
- The prediction behind `crit-ft` was wrong. A critic that values v2's actions far below the measured return does not by itself push the actor away: `v6-ft-min` starts with the largest gap (-2.6 to -5.9 near the fly) and its actor moves 0.03 to 0.09 and stays there. Five times more critic-only steps also did not close the gap (-3.2 to -5.2 at 300,000), which fits the caveat written before the run (part of the gap is a correct value of the noisy policy).
- Under the mean target the critic's value rises above the measured return where the fly is far or lost (`v6-ft-mean` s0 at the end: +3.1 far, +6.7 lost; s1: +7.2, +14.6, and value 11.3 at episode start against a measured return of -14.6). Under the default target it stays below in every band. This looks like overestimation that the minimum of two critics normally prevents; it is an observation from nine runs, not a tested cause.

### Correction, 2026-11-30 (UTC), after the verdict commit 647473a

The first version of this section said that `v6-ft-min`'s command had never been run under version 7. That was wrong. `g99-ft` of `gate-gamma.md` is that run: its recorded config differs from `v6-ft-min`'s in two entries only, `evade_laser` (true against false) and an explicit `gamma: 0.99`, which is the default value (`runs/_ops103/cfgdiff.sh`, seed 0 of each). The agent had told the user the same wrong thing and the user ordered the run on that basis ("진행해. 커밋도 해"); the run was not started because it would repeat `g99-ft`.

The pair that the control was built to give therefore already exists (post hoc pairing; the two conditions ran on different instances and commits, 26f16c1 and 0fd5f50):

| same command, default critic target | environment of training | measured with the beam reaction off | measured under version 7 |
| --- | --- | --- | --- |
| `v6-ft-min` | beam reaction off | 0.973 / 2.683 | 0.780 / 5.291 |
| `g99-ft` | version 7 | 0.715 / 5.345 | 0.395 / 7.754 (models 0.470, 0.180, 0.535) |

Reading: with the default critic target the procedure keeps v2 where the fly does not react to the beam and loses captures where it does. For this procedure the loss under version 7 comes from what version 7 changes, which is the second declared consequence ("the procedure is sound in v2's own environment") applied to the default target only. With the mean target the procedure breaks v2 in both environments (`v6-ft-mean` 0.345, `mean-ft-c` 0.407), so the runs that carried it still say nothing about version 7 on their own.

Not decided by any run so far: why training under version 7 pulls a working aimer away. No next experiment is declared here.
