# Why fine-tuning lost the captures — value check

Date: 2026-11-28. No training. Ordered by the user after the verdict of `gate-gamma.md` ("학습 없이 재는 방법부터
진행해"). Scripts: `diagnosis/value_check.py`, `diagnosis/value_pairs.py`. Outputs: `runs/_diag103/value/` (gitignored).

## Answer

The critic was wrong, and the phase that was meant to protect the actor made it wrong. While only the critic was
trained (steps 50,000-100,000, actor frozen at aimer v2), its value for v2's own behaviour drifted down by about 5 at
the start of an episode, although the behaviour and its real return did not change. The actor was then updated against
a critic that undervalued the capturing policy, and the real return under SAC's own objective (discount 0.99) fell
within 25,000 steps in all three runs.

Measured: the drift, its size, the fall of the real discounted return, and (follow-up section) that the drift comes
from SAC's target taking the smaller of its two critics: with the mean instead, the value stays at the real return.

## Method

Checkpoints of the three `g99-ft` runs (discount 0.99; warm-up to 50,000, critic only to 100,000). Each checkpoint is
rolled out in its training environment (version 7, rule fly, the fire rule, actions sampled as in training), seeds
20000-20029, 30 episodes. Per step the critic's value `min(Q1, Q2)(s, a)` is recorded and compared with the return
that followed, computed like SB3's target (discount 0.99, entropy term included).

`q0` and `G0` are the critic's value and the realised discounted return at the first step of the episode. The start
states are the same for every checkpoint and no step is selected by the episode's outcome, so these two columns are
the clean comparison. (The all-steps bias printed by the script leaves out the tails of episodes cut by the time
limit and therefore over-represents captured episodes; it is reported by the script but not used here.)

## Measurements

| run | step | actor | capture (sampled) | episode return | G0 (real) | q0 (critic) | q0 - G0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s0 | 50,000 | v2 | 0.867 | -15.5 | -9.52 | -9.45 | +0.07 |
| s0 | 75,000 | v2 | 0.867 | -15.5 | -9.52 | -12.21 | -2.69 |
| s0 | 100,000 | v2 | 0.867 | -15.5 | -9.52 | -14.37 | -4.85 |
| s0 | 125,000 | updated | 0.133 | -40.0 | -11.67 | -12.46 | -0.79 |
| s0 | 500,000 | updated | 0.467 | -31.2 | -10.06 | -15.06 | -5.00 |
| s1 | 50,000 | v2 | 0.500 | -20.2 | -9.71 | -10.27 | -0.56 |
| s1 | 75,000 | v2 | 0.500 | -20.2 | -9.71 | -12.76 | -3.05 |
| s1 | 100,000 | v2 | 0.500 | -20.2 | -9.71 | -14.95 | -5.23 |
| s1 | 125,000 | updated | 0.000 | -68.2 | -14.28 | -11.55 | +2.73 |
| s1 | 500,000 | updated | 0.033 | -37.1 | -11.00 | -13.61 | -2.61 |
| s2 | 50,000 | v2 | 0.833 | -12.0 | -9.12 | -9.21 | -0.08 |
| s2 | 75,000 | v2 | 0.833 | -12.0 | -9.12 | -12.07 | -2.94 |
| s2 | 100,000 | v2 | 0.833 | -12.0 | -9.12 | -14.23 | -5.11 |
| s2 | 125,000 | updated | 0.067 | -34.7 | -11.17 | -12.21 | -1.05 |
| s2 | 500,000 | updated | 0.100 | -25.4 | -9.68 | -11.44 | -1.76 |

1. **The critic v2 brought from version 6 was calibrated under version 7.** At step 50,000 nothing has been updated;
   q0 is within 0.6 of the real return in all three runs.
2. **Critic-only training made it worse, steadily.** Same actor, same rollouts, same real return; q0 falls by about
   2.9 after 25,000 steps and about 5.1 after 50,000.
3. **For the policy that no longer captures the critic is much nearer.** At 125,000 the error is -0.8, +2.7, -1.1.
   So at the moment the actor starts to move, the critic rates the capturing behaviour at about -14.5 and comes to
   rate the non-capturing behaviour at about -12; the real values are about -9.5 and -11.2 to -14.3. The ranking is
   inverted.
4. **The real return under SAC's own objective fell.** Paired on the same seeds, G0 from step 100,000 to 125,000:
   -2.15 (95% -3.07 to -1.23), -4.57 (-6.42 to -2.75), -2.04 (-2.80 to -1.31); P(higher) 0.000 in each. The critic
   had promised a gain: at the states of step 100,000 it values the actions of the step-125,000 actor +0.044, +0.048,
   +0.044 per step above the actions of the actor it was trained with.
5. **By the end the discounted return has mostly recovered while the captures have not.** G0 at 500,000 against
   100,000: -0.54 (95% -1.66 to +0.64), -1.29 (-2.23 to -0.47), -0.56 (-1.31 to +0.19). The undiscounted episode
   return stays 13 to 17 lower. With discount 0.99 the start of an episode barely sees a capture that is 200 steps
   away (0.99^200 = 0.13), so a policy that hovers near the fly scores almost the same as one that captures.

## What this changes

- The verdict's statement that the updates lose a better policy holds under the discounted objective too (point 4),
  not only for the undiscounted training return.
- "The critic misjudges actions v2 never took" (the agent's candidate on 2026-11-28) is not what was found. The
  error is in the value of v2's **own** actions, and it appears during training on v2's own data.
- The critic-only phase of `--init-critic-steps` did harm here. Point 1 says it was not needed for discount 0.99: the
  loaded critic already fitted.
- Point 5 keeps the discount in play as a second, separate reason why captures are not recovered once lost: under
  0.99 there is little to gain by returning to them. `g999-*` did not test this cleanly because those runs did not
  learn to track at all.

## Open

Written before the follow-up below, which confirmed the first candidate and ruled out the second.

Why the critic drifts down on data of a fixed capturing policy. Candidates, none measured:
- SAC's target takes the smaller of two critics. Where the outcome is two-valued (a shot captures or the fly flees)
  the two critics disagree more, the smaller one is systematically low, and bootstrapping carries that along about
  100 steps (1 / (1 - 0.99)). A bias of 0.05 per step would give the 5 measured. This would also explain why the
  hovering policy, whose returns are smooth, is valued correctly.
- The buffer in the critic-only phase is small (50,000 to 100,000 transitions) for one update per step.
- The pilot (no critic-only phase) lost the captures too, so the drift may also happen while the actor is updated;
  its checkpoints were not kept.

Tests that would separate these: refit the critic offline on rollouts of the fixed v2 with the mean of the two
critics instead of the minimum, or with one critic, and read q0 against G0 (trains a critic only, local, minutes);
or fine-tune with the loaded critic kept and no critic-only phase beyond the buffer warm-up — which the pilot already
did, and it failed.

## Follow-up: the drift comes from taking the smaller of the two critics

Measured the same day (`diagnosis/critic_refit.py`; trains a critic only, the actor is never touched). For each of
the three v2 models, 50,000 transitions of v2 acting under version 7 were collected once (sampled actions, no update).
The loaded critic was then updated on that fixed data for 30,000 steps exactly as SAC does, changing only how the
two target critics are combined. Readout: the critic's value at the first step of seeds 20000-20029 (`q0`, as above).

| model | real G0 | start | min, 7,500 / 15,000 / 30,000 updates | mean, 7,500 / 15,000 / 30,000 | own target, 30,000 |
| --- | --- | --- | --- | --- | --- |
| s0 | -9.52 | -9.44 | -10.03 / -10.92 / -12.84 | -9.34 / -9.36 / -9.61 | -9.62 |
| s1 | -9.71 | -10.26 | -10.24 / -11.00 / -12.79 | -9.37 / -8.96 / -9.05 | not run |
| s2 | -9.12 | -9.21 | -9.43 / -10.15 / -12.34 | -8.70 / -8.23 / -8.60 | not run |

- With the minimum (SAC as it is) the value falls by 2.5 to 3.4 in 30,000 updates and is still falling; this repeats
  offline what the critic-only phase did in the runs (-2.9 at 25,000 steps).
- With the mean, or with each critic bootstrapping from itself, it stays within 0.7 of the real return.
- So the downward drift is the clipped double-Q target, not the data, the buffer size or the optimizer.
- The two critics differ by only 0.01 to 0.04 at the start states themselves. The disagreement that the minimum
  picks up must sit at other states and reach the start by bootstrapping; where it sits (near the fly, around a
  shot) is not measured.

Not shown by this: that fine-tuning with a mean target keeps the captures. That needs a training run (a `--critic-target
mean` option and its own gate). The pilot, which had no critic-only phase, also lost captures; the same pessimism would
act there while the actor trains, but that is an inference.

## Limits

30 episodes per checkpoint, three runs, one condition (`g99-ft`). Checkpoints exist every 25,000 steps, so "within
25,000 steps" is the resolution. Actions are sampled, so capture rates differ from the gate's deterministic ones.

## Reproduce

```
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/value_check.py --config <run> \
    --model <label>=<run>/checkpoints/step_0100000.zip --next <run>/checkpoints/step_0125000.zip --episodes 30 --out <dir>
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/value_pairs.py <dir> <label A> <label B>
```
