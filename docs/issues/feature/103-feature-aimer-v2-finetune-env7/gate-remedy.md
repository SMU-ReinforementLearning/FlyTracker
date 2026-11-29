# Gate — a larger network and three ways to keep the actor from following an unreliable critic, under version 7

<!-- Every section above "Verdict" was written BEFORE any candidate was trained or measured. -->

Written 2026-11-29 (UTC), before any model of this gate was trained. Eighth gate document of this issue.

Why: `diagnosis.md`, Follow-up 5. Near the fly under version 7 the critic promises a gain for the actor's new actions, the actions really lose, and the promise is uncorrelated with the real gain; the same change in the opposite direction loses about as much. The user asked whether the size of the network is the limit and ordered the test ("네트워크 키워서 실험 돌려"), and then ordered three remedies the agent had named to be tested as well ("이것도 다 실험해봐"): holding the actor near v2 (as TD3+BC does), valuing unseen actions low (CQL), and more critics.

Numbers known when this was written: everything in `gate-mix.md` and `diagnosis.md`. Smoke runs of at most 1,600 steps checked the new options (shapes, reload, that weight 0 trains exactly as plain SAC); nothing was measured on them.

## Question

Does a model trained under version 7 with one of these changes catch the fly faster than aimer v2?

## Baseline

Aimer v2 under version 7, `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, frozen, sha256 `1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567` (0.843 / 4.851 s). Truth `docs/issues/feature/101-feature-sac-aim-fire-env7/gate/truth.csv`, sha256 `eb8cdd78c937e285a4a0f589e05c385a5a903a446334c3e8631ab49b7ce76c57`.

## Candidates

Training seeds 0, 1, 2. Fine-tuning candidates use `g99-ft`'s command (source models and sha256 as in `gate-gamma.md`) plus one option: `--algo sac --steps 500000 --eval-every 25000 --eval-episodes 3 --device cpu --control accel --fire rule --reward action_change=1.0 --init-from <v2 run of seed k> --init-warmup 50000 --init-critic-steps 50000 --seed <k>`. The final model is used; no checkpoint is selected.

| name | added option | what it changes |
| --- | --- | --- |
| `new256` | `--critic-net 256,256` | control: v2's critic is thrown away and a critic of the same size starts untrained |
| `net512` | `--critic-net 512,512,512` | fresh critic, three layers of 512 (about 8 times the weights) |
| `net1024` | `--critic-net 1024,1024` | fresh critic, two layers of 1024 (about 16 times the weights) |
| `ens5` | `--n-critics 5` | five fresh critics of 256,256; target and actor use the smallest of the five |
| `bc1` | `--bc-weight 1` | actor loss plus 1 x mean squared distance between the actor's and v2's noise-free actions; v2's critic kept |
| `bc10` | `--bc-weight 10` | the same with weight 10 |
| `cql1` | `--cql-weight 1` | critic loss plus 1 x (logsumexp of the values of 10 random and 10 policy actions minus the value of the buffer's action); v2's critic kept |
| `scratch512` | no `--init-*`; `--steps 1000000 --eval-every 50000 --critic-net 512,512,512 --actor-net 512,512,512` | from scratch under version 7 with larger actor and critics (`v7-rule` of #101 is the same at 256,256) |

`g99-ft` (v2's critic kept, nothing added) exists and is not retrained; comparisons with it are reported, not gated, because it ran on another instance and commit.

The values (sizes, 5 critics, weights 1 and 10, weight 1) are the agent's choice and were not tuned; one value each, except the anchor, because its useful range is unknown: a small weight may not hold, a large one may only freeze v2.

## Metric

As in `gate-gamma.md`: per evaluation seed `time` (10 s when not captured), `capture`, `misfires`, `grazes`, `wall_shots`; mean over the three models of a candidate; `mae` against the truth; paired bootstrap, 10,000 resamples, seed 42; deterministic policies. Each model is also measured with the beam reaction off and against the neural fly, reported only.

## Data

Evaluation seeds 20000-20199, N = 200, rule fly, version 7. Training evaluations use seeds from 10000.

## Gate

- A candidate passes when P(better than v2) >= `0.90` on `time`.
- Exclusions as in `gate-lr.md`: P(misses fewer flies than v2) < 0.10 on `capture` -> not adopted; any model with P(better than pooled v2) < 0.50 on `time` -> undecided; a missing seed or fewer than three final models is a failed run.
- Eight candidates are eight looks. A pass at P below 0.95 is reported as "passes, eight looks" and needs a repeat with new training seeds before v3 is named. If more than one passes, the one with the highest P on `time` is the candidate for v3 and the others are reported.

## Readings, declared now

Per candidate, from the training evaluations, `departure.py` (reference step 100,000, band "near") and `advantage.py` (reference 100,000, new 125,000, band "near"); not for `scratch512`, which has no reference:

- **Keeps capturing**: as in `gate-gamma.md` (final evaluation at least 2 of 3 in at least two runs, and last-fifth training episode length below 400 in at least two runs).
- **The actor stays**: action change near the fly at step 125,000 at most 0.10 in at least two of three seeds (`g99-ft` 0.18, 0.37, 0.22).
- **The critic ranks**: rank correlation of promise and real gain at h = 1 at least 0.20 in at least two of three seeds (`g99-ft` -0.12, -0.12, -0.06).

Conclusions, fixed now:

| observed | conclusion |
| --- | --- |
| `net512` or `net1024` keeps capturing and `new256` does not | the size of the critic is part of the limit |
| `new256` keeps capturing | a fresh critic keeps the aimer, whatever its size; the loaded critic was part of the fault |
| neither `net512` nor `net1024` keeps capturing | a larger critic of these sizes does not remove the fault under this procedure |
| `net512` or `net1024`: the critic ranks, and it does not keep capturing | ranking nearby actions is not what was missing |
| `bc1` or `bc10` keeps capturing and passes the gate | holding the actor near v2 lets training improve on v2; candidate for v3 |
| `bc1` or `bc10` keeps capturing and does not pass | the anchor protects v2 and training adds nothing measurable |
| neither `bc1` nor `bc10` keeps capturing | the anchor at these weights does not hold the actor |
| `cql1` or `ens5` keeps capturing | a pessimistic value for unseen actions keeps the aimer (for `ens5` only if `new256` does not) |
| `scratch512` passes, or reaches at least 0.70 capture where `v7-rule` has 0.478 | size limits learning from scratch under version 7; below 0.60: it does not, at this size |

The agent's expectation, written so it can be checked: the larger critics will not keep capturing (the control's critic of the same default size ranks no better where there is nothing to lose); `bc10` will keep capturing without passing.

Limits known now: fresh critics get the same 50,000 critic-only steps as a loaded critic; one value per method; `ens5` changes two things against `g99-ft` (fresh critics and their number), `new256` separates them.

## Verdict

**Not measured. The runs were stopped on the user's order at 2026-11-29 22:06 UTC, about 40 minutes after they started (21:26 UTC), so that the work goes to issue #108.** None of the 24 runs finished and no candidate was measured on the gate seeds, so no candidate is adopted or rejected by this gate, and none of the declared readings was evaluated. The training evaluations seen before the stop (3 episodes each, at most 175,000 steps) are not evidence for either side. If the gate is run again, it starts from zero under the same declaration; the partial runs on the instance are not fetched.
