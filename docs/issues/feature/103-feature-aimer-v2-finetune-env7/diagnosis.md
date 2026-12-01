# Why fine-tuning lost the captures — value check

Date: 2026-11-28. No training. Ordered by the user after the verdict of `gate-gamma.md` ("학습 없이 재는 방법부터
진행해"). Scripts: `diagnosis/value_check.py`, `diagnosis/value_pairs.py`. Outputs: `runs/_diag103/value/` (gitignored).

## Answer

Read Follow-up 3 first: it is the latest and the closest look. The paragraph below is the first answer; the drift it
describes is real, but removing it (Follow-up 2) did not keep the captures.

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

## Follow-up 2: the mean target did not keep the captures; what the policies do instead

Added 2026-11-28 after `gate-mean.md` (both gates rejected). The min target's pessimism above is real, but it is **not
the cause** of the loss: with the mean target the critic is calibrated through the critic-only phase and the captures
are still gone within 25,000 steps of actor updates, the critic then erring the other way (q0 -4 to -6 against a real
-14 to -15). The "Answer" above stands as a measurement of the critic and is withdrawn as the explanation.

`diagnosis/behaviour.py`, no training, 20-40 episodes from seed 20000, single runs (v2 = `step_0000000.zip` of
`mean-ft-s<k>`; outputs `runs/_diag103/behaviour/`, gitignored):

| model, actions | capture | shots / grazes per episode | action std within 5 mm / elsewhere | G0 |
| --- | --- | --- | --- | --- |
| v2 s0, sampled | 0.85-0.90 | 8.3 / 7.1 | 0.057 / 0.44 | -8.4 |
| v2 s0, deterministic | 0.925 | 6.7 / 5.6 | | -8.4 |
| v2 s0, sampled, fire rule off | 0 | 0 / 0 | | -10.2 |
| v2 s1, sampled; fire rule off | 0.45; 0 | 12.6 / 11.3; 0 / 0 | | -9.05; -9.4 |
| `mean-scratch` s1 final, deterministic | 0.70 | 8.0 / 6.6 | 0.105 / 0.23 | -8.1 |
| `mean-scratch` s1 final, sampled | 0.05 | 25.0 / 22.6 | 0.120 / 0.24 | -9.8 |
| `mean-scratch` s2 final, deterministic; sampled | 0.73; 0.13 | 7.0 / 5.6; 20.8 / 18.4 | 0.108 / 0.22 | -8.9; -10.3 |
| `mean-scratch` s0 final, sampled | 0.00 | 19.4 / 16.6 | | -10.0 |
| `mean-ft-c` s0 final, sampled | 0.20 | 15.4 / 13.3 | | -10.5 |
| `mean-ft` s0 at 75,000; 125,000; final, sampled | 0.10; 0.00; 0.00 | 4.2 / 3.4; 0.4 / 0.2; 8.9 / 6.8 | | -11.5; -12.4; -13.1 |
| `mean-ft-c` s0 at 125,000, sampled | 0.05 | 2.0 / 1.7 | | -13.7 |

1. **The sampling noise removes the captures of models trained under version 7.** The same `mean-scratch` model
   captures 0.70-0.73 deterministically and 0.05-0.13 with its own noise; v2 loses almost nothing (0.925 against
   0.85-0.90). Near the fly v2's noise is half as large. Training acts with the noise, so training episodes hold almost
   no captures (episode length 482-488) although the measured, deterministic policy captures.
2. **The capture is a small part of what SAC optimises.** v2's G0 of -8.4 is lost -7.6 (the search before the fly is in
   view), beam -1.4, time -0.8, action change -0.2, capture +1.6. With the fire rule off (same aim, no shot, no
   startle, no capture) G0 is -10.2 (s0) and -9.4 against -9.05 (s1): shooting is worth 0.35-1.8, all of it the capture
   term, against critic errors of 5-10.
3. **A graze costs nothing in the shaping terms.** Per-step reward in the 25 steps before a grazing shot and the 25
   after: -0.043 before, -0.035 after for v2, and no worse after in any model. The only cost of a graze is the capture
   that did not happen. "The reward prefers not to touch the fly" is not supported.
4. **After the collapse the beam is far away, not hovering beside the fly.** `mean-ft` s0 at 125,000: beam beyond
   20 mm in 69% of steps, 0.38 shots per episode; `mean-ft-c` s0 at 125,000: fly out of view in 74% of steps.

Reading (the agent's, not measured as a cause): under version 7 a shot spoiled by noise startles the fly; with no
captures in the data nothing pushes the noise down near the fly (training under version 6 did, to 0.057), and the
capture term is too small to stand out from the critic's error. This accounts for training from scratch falling short
of v2 and for captures not coming back after fine-tuning collapses. It does not account for the first departure in
fine-tuning (point 4), which is still open. `gate-noise.md` tests both points by training.

## Follow-up 3: the captures go in the first 1,000 actor updates, through a small change of aim near the fly

`gate-noise.md` rejected both points of the reading above: a lower entropy target and a capture reward of 50, from
scratch and from v2, were all worse than v2 and worse than their controls, and no declared reading was supported. The
two observations of Follow-up 2 stand as measurements; neither is the cause. Fine-tuning lost the captures at the
first evaluation after the actor updates began in all 21 fine-tuning runs of this issue's gates.

So the first departure was looked at directly. One run (`mean-ft-c` seed 0 again: v2 seed 0, 50,000 steps of data,
50,000 steps of critic only, mean target) was repeated to 130,000 steps with a checkpoint every 1,000 steps. All
rollouts below are without sampling noise, from seed 20000.

**1. The captures are gone after 1,000 steps of actor updates** (`departure.py`, 10 episodes per checkpoint;
`g0` = real discounted return from the first step, `q0` = the critic's value of the first state and action):

| step | capture | g0 | q0 |
| --- | --- | --- | --- |
| 100,000 (actor not yet updated) | 0.9 | -9.86 | -9.74 |
| 101,000 | 0.1 | -11.40 | -9.78 |
| 105,000 | 0.0 | -12.87 | -8.89 |
| 110,000 | 0.0 | -13.00 | -6.99 |
| 122,000 | 0.0 | -13.00 | -5.80 |

Capture stays between 0.0 and 0.2 at every checkpoint from 101,000 to 122,000. The critic is right before the actor
moves and then drifts upward while the real return stays near -13.

**2. The actor moved least near the fly.** On the 4,543 states v2 visits in 20 episodes (`near`: fly in view and beam
within 5 mm, 21%; `far`: in view and farther, 24%; `lost`: not in view, 55%), mean absolute difference between the
action at 101,000 and v2's action, as a share of the action range: near 0.128, far 0.274, lost 0.620. Action standard
deviation near the fly: 0.054 at 100,000, 0.082 at 101,000, 0.214 at 122,000.

**3. The change near the fly alone removes the captures** (`hybrid.py`, 20 episodes; the actor of step 101,000 in
the named bands, v2 in the others):

| actor of 101,000 used in | capture | mean steps |
| --- | --- | --- |
| none (v2) | 0.90 | 227 |
| near | 0.05 | 494 |
| far | 0.80 | 295 |
| lost | 0.85 | 226 |
| near and far | 0.00 | 500 |
| all | 0.05 | 493 |

The largest change (lost states) is harmless; the smallest (near the fly) costs everything.

**4. The critic promised almost nothing for the move.** On v2's states, the critic's value of the new actor's action
minus its value of v2's action at 101,000: near +0.039, far +0.046, lost +0.069. The real start return fell by 1.5.

Reading (the agent's, not tested): near the fly v2 acts within a standard deviation of 0.054, so a critic trained on
v2's data has seen nothing 0.13 away and its slope there is noise. Adam moves the actor by about the learning rate per
step whatever the size of the slope, so 1,000 steps are enough to leave the narrow region where the aim holds a
1.25 mm circle for 0.15 s. This would also explain why changing what the critic aims at (min or mean target, discount,
entropy target, capture reward) did not help: none of them gives the critic information about actions it has not
seen. Not shown: that this is the mechanism rather than one consistent with it, and whether the same holds for
training from scratch. Tests that would decide it, none run yet: a much smaller actor learning rate; a penalty for
leaving v2's action near the fly; wider action noise while the critic alone is trained.

Limits of this follow-up: one run, one seed; 10-20 episodes per number; the hybrid test was done at one checkpoint.

## Follow-up 4: where the conclusion stands after the control, and what version 7 does to the same procedure

Written 2026-11-29 (UTC). No model was trained for this section. Everything in it is post hoc: it pairs runs of two gates and adds rollouts of their checkpoints.

### Where the conclusion stands

| claim | status | evidence |
| --- | --- | --- |
| No fine-tuned model of this issue beats aimer v2 under version 7 (0.843 / 4.851 s) | measured | every gate: `gate-gamma.md`, `gate-mean.md`, `gate-noise.md`, `gate-lr.md`, `gate-control.md` (all rejected, P 0.000 on time) |
| `--critic-target mean` breaks v2 by itself | measured | `gate-control.md`: in v2's own environment 0.345 / 7.342 s with it, 0.973 / 2.683 s without (v2 0.982 / 2.611 s) |
| The runs that carried `--critic-target mean` (18 runs of `gate-mean.md`, `gate-noise.md`, `gate-lr.md`, and `crit-ft`) say nothing about version 7 on their own | follows from the row above | declared consequence in `gate-control.md` |
| The procedure itself (`--init-from`, 50,000 buffer-only steps, 50,000 critic-only steps) is sound | measured, in v2's environment only | `v6-ft-min`: 62 of 63 training evaluations 3 of 3 |
| With the default critic target, fine-tuning under version 7 loses captures | measured, three runs | `g99-ft` (`gate-gamma.md`): 0.395 / 7.754 s; its config differs from `v6-ft-min`'s only in `evade_laser` and an explicit default gamma |
| A longer critic-only phase helps | not supported | `crit-ft`: 0 of 3 at the first evaluation after release in all runs (confounded with the mean target) |
| A lower actor learning rate helps | not supported | `gate-lr.md`: 0.543, 0.273, 0.472 (confounded with the mean target) |
| Why training under version 7 pulls the aimer away | open; reading below | this section |

Two statements of the agent were wrong and are corrected in the documents: that a 1/300 actor rate would hardly move the actor (`gate-lr.md`), and that the default-target run under version 7 had never been made (`gate-control.md`, "Correction").

### The pair: `g99-ft` (trained under version 7) and `v6-ft-min` (trained with the beam reaction off)

Same command, default critic target, seeds 0, 1, 2 in every list. Checkpoint 100,000 is still v2's actor (frozen until then); 500,000 is the end. Rollouts in each run's own training environment, evaluation seeds from 20000; 60 episodes per row for behaviour, 20 for the critic comparison.

Return with sampling noise (what SAC collects and optimises), undiscounted; in brackets discounted from the first step:

| run | checkpoint 100,000 | checkpoint 500,000 |
| --- | --- | --- |
| `g99-ft` | -16.0, -21.8, -17.1 (-8.4, -9.0, -8.6) | -34.1, -38.9, -26.5 (-10.5, -10.8, -9.6) |
| `v6-ft-min` | -12.0, -5.3, -5.3 (-6.5, -5.9, -5.6) | -8.4, -9.0, -3.8 (-5.7, -6.3, -5.0) |

Under version 7 the fine-tuned policy is worse on the training objective itself. The loss is not a mismatch between what is optimised and what the gate measures.

What changed in behaviour, `g99-ft`, with sampling noise, 100,000 -> 500,000:

| | seed 0 | seed 1 | seed 2 |
| --- | --- | --- | --- |
| capture | 0.85 -> 0.40 | 0.42 -> 0.03 | 0.65 -> 0.15 |
| beam-distance term of the return | -4.6 -> -12.6 | -11.3 -> -17.2 | -8.7 -> -11.7 |
| share of steps with the fly alarmed | 0.29 -> 0.15 | 0.37 -> 0.13 | 0.36 -> 0.39 |
| grazes per episode | 6.4 -> 5.1 | 12.1 -> 5.0 | 9.4 -> 15.8 |

The beam ends up farther from the fly in all three; in two of three the fly is alarmed less often.

Critic and actor on the states v2 visits (`departure.py`, reference 100,000; "near" = fly in view and beam within 5 mm):

| | `g99-ft` | `v6-ft-min` |
| --- | --- | --- |
| critic value of v2's actions minus v2's measured return at release, near | -11.5, -12.7, -12.2 | -2.6, -5.9, -3.4 |
| the same, fly not in view | -5.4, -8.8, -7.9 | -2.1, -8.6, -6.7 |
| the same at the end, near | -12.9, -12.0, -9.0 | -2.4, -5.5, -2.5 |
| action change near the fly at 125,000 | 0.18, 0.37, 0.22 | 0.04, 0.08, 0.04 |
| action change near the fly at the end | 0.16, 0.26, 0.17 | 0.04, 0.09, 0.03 |
| capture without noise at 125,000 (10 episodes) | 0.2, 0.0, 0.1 | 0.9, 1.0, 0.9 |

The measured return in this comparison is v2's without sampling noise. Noise lowers v2's discounted return by 0.1 to 1.0 under version 7 (above), so it explains a small part of the -12.

Sampling noise costs v2 captures only under version 7: 0.85, 0.42, 0.65 with noise against 0.85, 0.73, 0.85 without; with the reaction off 0.93, 1.00, 0.98 both ways.

### Reading (the agent's, untested)

Under version 7 the outcome near the fly is the most random part of an episode: a graze startles the fly and the aimer loses it, a full hit ends the episode with the capture bonus. Taking the smaller of two critics lowers the value most where the two critics disagree most, and they disagree most where the return is most random. The critic then tells the actor that the states near the fly are worth less than they are, the actor keeps the beam farther away, and the captures go. With the mean target the error goes the other way (`gate-control.md`: values above the measured return where the fly is far or lost) and v2 is lost in both environments.

What has been measured is that the three things occur together under version 7 and not with the reaction off: a critic far below the return near the fly, an actor that moves away from the fly, and a lower return. That one causes the other has not been tested.

### Test that follows

A critic target between the two (`--critic-min-weight`), with `g99-ft`'s command under version 7: `gate-mix.md`.

Result (added after `gate-mix.md` was measured): the reading above is **not supported**. With weights 0.75, 0.5 and 0.25 the gap near the fly at release shrinks from about -12 to -9.5, -7.4 and -5.6, and in all nine runs the actor still changes its actions near the fly by 0.15 to 0.59 within 25,000 steps and loses the captures (pooled capture 0.488, 0.398, 0.447). The level of the critic's value is not what pulls the actor away. In the table at the top of this section, the row "Why training under version 7 pulls the aimer away" stays open.

## Follow-up 5: the critic's promise for the moved actor against what the moved actions really earn

2026-11-29 (UTC), local, no training. The user asked to check the agent's next reading: near the fly under
version 7 the critic misjudges which action is better. The reading and the way to decide were written in the
management document before the six runs were measured; the mirror branch was added after a smoke run of 2 episodes.

Method (`diagnosis/advantage.py`): the reference (checkpoint 100,000, actor = v2) is rolled out without sampling
noise, 20 episodes; every 7th state is a branch point. There the environment is copied and played without noise,
at most 300 steps: (a) the reference throughout, (b) the actor of checkpoint 125,000 for h steps (1, 5, 25), then
the reference, (c) the mirror: the action `2 * a_ref - a_new` for h steps, then the reference. Real gain = discounted
return of (b) minus (a); the copies replay exactly (asserted), so the difference comes from the h actions alone.
Promise = `Q(s, a_new) - Q(s, a_ref)`, mean of the two critics, of the critic at 125,000 (the critic at 100,000
gives the same picture). Runs: `g99-ft` (version 7) and `v6-ft-min` (beam reaction off), seeds 0, 1, 2.

Near the fly (in view, beam within 5 mm), per seed:

| | `g99-ft` (version 7) | `v6-ft-min` (reaction off) |
| --- | --- | --- |
| branch points | 137, 183, 210 | 36, 33, 31 |
| actor's change of action | 0.18, 0.38, 0.21 | 0.04, 0.07, 0.04 |
| promise, mean | +0.054, +0.114, +0.034 | +0.010, -0.002, +0.011 |
| share of points with a positive promise | 0.68, 0.75, 0.58 | 0.61, 0.52, 0.65 |
| real gain, mean, h = 1 | -0.97, -0.64, -0.54 | -0.09, -0.24, -0.00 |
| real gain, mean, h = 5 | -1.50, -1.45, -1.21 | -0.25, -0.71, -0.21 |
| real gain, mean, h = 25 | -2.57, -2.79, -2.44 | -0.50, -1.45, -0.51 |
| real gain, median, h = 25 | -0.86, -1.07, -1.12 | -0.016, -0.011, -0.023 |
| share of points with a negative real gain, h = 25 | 0.84, 0.84, 0.80 | 0.83, 0.85, 0.97 |
| captures: reference -> after 25 new actions | 0.97 -> 0.86, 0.65 -> 0.51, 0.88 -> 0.69 | 1.00 -> 1.00 (all three) |
| mirror: real gain, mean, h = 25 | -2.20, -2.31, -1.87 | -0.14, -1.74, -0.71 |
| mirror: captures after 25 actions | 0.87, 0.54, 0.69 | 1.00 (all three) |
| share of points where the new actions do better than the mirror, h = 1 / 25 | 0.56, 0.48, 0.58 / 0.41, 0.27, 0.33 | 0.50, 0.67, 0.48 / 0.42, 0.39, 0.48 |
| rank correlation of promise and real gain, h = 1 | -0.12, -0.12, -0.06 | -0.21, -0.25, -0.09 |

Away from the fly (`far`, in view and beyond 5 mm), h = 25: promise +0.10, +0.13, +0.10 and real gain -1.99, -1.13,
-0.64 for `g99-ft`; promise +0.07, +0.12, +0.10 and real gain -0.45, -1.46, -0.17 for `v6-ft-min`. Captures after
25 new actions: 0.95 -> 0.84, 0.58 -> 0.52, 0.66 -> 0.62 against 1.00 -> 1.00.

Measured:

- Under version 7 near the fly the critic promises a gain for the actor's new actions and the new actions really
  lose, in all three seeds. This is the outcome the declared reading names as support.
- The promise carries no information about the real gain: the rank correlation is zero or slightly negative, and
  the new actions do not do better than the same change in the opposite direction (at h = 25 they do worse in
  59-73% of points). This holds in both environments. The critic does not rank actions correctly in the control
  either.
- What differs between the environments is the cost of a change and the size of the change. With the beam reaction
  off, 25 changed actions never cost a capture (1.00 -> 1.00, new and mirror) and the median loss is 0.01-0.02; under
  version 7 they cost 11-19 points of capture near the fly and the median loss is about 1. And near the fly the
  version-7 critic promises 3-10 times more and the actor moves 3-5 times more.
- Away from the fly the critic promises a gain that is not there in both environments, and the actor moves about
  as far in both (0.3-0.5).

Reading (the agent's): the fault is not special to version 7's critic. In both environments the critic cannot tell
which nearby action is better, and the actor follows differences in its value that are noise. With the beam
reaction off this is harmless, because every action near v2's still captures. Under version 7 any change of that
size near the fly loses captures, so the same noise costs return. This fits "any change hurts and the critic does
not see it" from the declaration, not "the critic points in a wrong direction".

Not explained: why the version-7 critic's promise near the fly is larger and the actor moves farther there
(the declared comparison does not separate cause and effect: an actor that has moved farther also gets a larger
promise from the critic trained along with it). And 25 changed actions cost 11-19 points of capture, while the
whole policy at 125,000 loses far more (evaluations 1, 0, 1 of 3); the rest comes from following the new actor
throughout, which this measurement does not split.

Size of what the critic would have to resolve: one changed action near the fly changes the real return by about
0.01 in the median (a few points when a later capture flips), while the same critics value v2's actions 5 to 12
away from the measured return (`q_ref_err`, Follow-up 4 and `gate-mix.md`). Candidate reasons, none measured:
(1) the buffer holds v2's own actions, whose spread near the fly is about 0.05, so other actions were hardly seen;
(2) under version 7 nearly equal states and actions end in a capture or a startle, so the regression target is
noisy; (3) the network (SB3's default, two layers of 256 for actor and for each critic) smooths a value that
changes sharply; (4) bootstrapped targets carry the critic's own error. The control's critic has the same network
and ranks no better, which speaks for (1) and (2) rather than (3). The user ordered the test of (3) on
2026-11-29: train with a larger network (`gate-remedy.md`).

Limits: the branch points lie on the reference's own noise-free rollouts, which mostly capture, so a change has
more to lose than to win; the mirror controls for this. One realisation per branch, heavy-tailed differences
(means far from medians), no interval computed. `v6-ft-min` has few points near the fly (31-36) because its
episodes are short. Outputs: `runs/_diag103/advantage/<run>-s<k>.json` (gitignored).

## Limits

30 episodes per checkpoint, three runs, one condition (`g99-ft`). Checkpoints exist every 25,000 steps, so "within
25,000 steps" is the resolution. Actions are sampled, so capture rates differ from the gate's deterministic ones.

## Reproduce

```
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/value_check.py --config <run> \
    --model <label>=<run>/checkpoints/step_0100000.zip --next <run>/checkpoints/step_0125000.zip --episodes 30 --out <dir>
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/value_pairs.py <dir> <label A> <label B>
# Follow-up 3: train with `--steps 130000 --eval-every 1000 --eval-episodes 1` (other flags as `mean-ft-c`), then
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/departure.py --run <run> --ref-step 100000 \
    --steps 100000,101000,...,122000 --out <file.json>
# Follow-up 5
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/advantage.py --run <run> --ref-step 100000 \n    --new-step 125000 --out <file.json>
python docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis/hybrid.py --run <run> --ref-step 100000 --step 101000
```
