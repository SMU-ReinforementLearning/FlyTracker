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

Not measured yet.
