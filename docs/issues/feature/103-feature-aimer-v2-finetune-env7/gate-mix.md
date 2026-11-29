# Gate — a critic target between the minimum and the mean, under version 7

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-30 (UTC), before any model of this gate was trained. Seventh gate document of this issue.

Why: `diagnosis.md`, Follow-up 4. With SB3's default critic target (minimum of two critics) the fine-tuning procedure keeps aimer v2 in its own environment and loses captures under version 7 (`g99-ft`, 0.395 / 7.754 s). Under version 7 the critic values v2's actions near the fly about 12 below the measured return and the actor moves away from the fly. With the mean target the critic errs upward and v2 is lost in both environments. The agent's reading is that the minimum undervalues the states near the fly and that this is what pulls the actor away. The user chose to test it ("1번으로 진행해").

Numbers known when this was written: everything in `gate-control.md` and `diagnosis.md`. A 1,600-step smoke run checked the option (weight 1 = default, weight 0 = mean target, identical critic parameters). No training run with a weight strictly between 0 and 1 existed beyond that smoke run, and nothing was measured on it.

## Question

Does a model fine-tuned from aimer v2 under version 7 with a critic target between the minimum and the mean catch the fly faster than aimer v2?

## Baseline

Aimer v2 under version 7, `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567` (0.843 / 4.851 s). Truth `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv`, sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

Training seeds 0, 1, 2; source models and sha256 as in `gate-gamma.md`. Command of `g99-ft` plus the weight: `--algo sac --steps 500000 --eval-every 25000 --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --init-from <v2 run of seed k> --init-warmup 50000 --init-critic-steps 50000 --seed <k> --critic-min-weight <W>`. The final model is used; no checkpoint is selected.

| name | W (weight of the minimum) |
| --- | --- |
| `mix75` | 0.75 |
| `mix50` | 0.50 |
| `mix25` | 0.25 |

The two ends exist already and are not retrained: W = 1 is `g99-ft` (`gate-gamma.md`), W = 0 is `mean-ft-c` (`gate-mean.md`). They ran on other instances and commits, so comparisons with them are reported, not gated.

## Metric

As in `gate-gamma.md`: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`; mean over the three models of a candidate; `mae` against the truth; paired bootstrap, 10,000 resamples, seed 42; deterministic policies. Each model is also measured with the beam reaction off and against the neural fly, reported only.

## Data

Evaluation seeds 20000-20199, N = 200, rule fly, version 7. Training evaluations use seeds from 10000.

## Gate

- A candidate passes when P(better than v2) >= `0.90` on `time`.
- Exclusions as in `gate-lr.md`: P(misses fewer flies than v2) < 0.10 on `capture` -> not adopted; any model with P(better than pooled v2) < 0.50 on `time` -> undecided; a missing seed or fewer than three final models is a failed run.
- Three candidates are three looks. If more than one passes, the one with the largest W (closest to SAC's default) is the candidate for aimer v3; the others are reported. A single pass among three at P between 0.90 and 0.95 is reported as "passes, three looks" and needs a repeat with new training seeds before v3 is named.

## Reading of the hypothesis, declared now

Measured with `departure.py` (reference step 100,000, 20 episodes, band "near") and the training evaluations, per candidate:

- **The gap shrinks**: in at least two of three seeds the critic's value of v2's actions near the fly at step 100,000 is at least 3 closer to the measured return than `g99-ft`'s of the same seed (-11.5, -12.7, -12.2).
- **The actor stays**: action change near the fly at step 125,000 at most 0.10 in at least two of three seeds (`v6-ft-min` 0.04, 0.08, 0.04; `g99-ft` 0.18, 0.37, 0.22).
- **Keeps capturing**: as in `gate-gamma.md` (final evaluation at least 2 of 3 in at least two runs, and last-fifth training episode length below 400 in at least two runs).

Conclusions, fixed now:

| observed | conclusion |
| --- | --- |
| some candidate: the gap shrinks and it keeps capturing | the reading is supported (not proven: one change, nine runs) |
| some candidate: the gap shrinks, and no candidate keeps capturing | the reading is not supported: a critic closer to the return near the fly does not keep the aimer |
| no candidate: the gap shrinks | the critic target is not what makes the gap; the reading stays untested |
| a candidate keeps capturing without the gap shrinking | reported as unexplained |

Passing the gate and supporting the reading are separate: a candidate can keep capturing and still not beat v2.

Reported next to it: training evaluations by step, training episode length and reward in five parts, `departure.py` at 100,000, 125,000 and 500,000 (all three bands, so that an upward error where the fly is far or lost is seen), each candidate against `g99-ft` and `mean-ft-c` on `time` and `capture`.

## Verdict

Not measured yet.
