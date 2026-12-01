# 85 정책 혼자 조종한 SAC 조준기가 빔 2~5 mm에서 멈추는 원인 재기

## Document Relations
- Issue: #85
- Branch: `85-chore-sac-alone-near-miss-diagnosis`
- Umbrella: (none)
- Status: done

## Summary
Measure why the #51 SAC aimers that steer alone (`sac-beam`, `sac-angle`) fail under the laser rule, using the saved models and no training. #51 rejected them on capture counts (21/600 and 3/600) and did not look further. A first look at the 9 published episodes of `sac-beam` (2026-11-25) showed the policy finds the fly, keeps it visible 76-97 % of the time and sits at a median 2.3-4.6 mm from the beam, but stays inside 1.25 mm for 0.04-0.08 s where 0.15 s is needed. The user (2026-11-25): the log-distance reward was already in place, so this should be diagnosed, not just rejected.

## Goal
Tell apart three explanations, each stated before measuring:
1. Action precision: the policy's steering output is too coarse or too noisy for a 1.25 mm hit (the rule tracker's action is the reference).
2. Weak reward over the last millimetres: the residual is a steady offset or lag the policy has no incentive to remove (penalty difference between 2.6 mm and 1.25 mm is about 0.006 per step; time penalty 0.01, action-change weight 0.01).
3. Training never saw captures: with SAC's exploration noise the hold of 0.15 s almost never happened, so the +10 was not learned from.

Measurements:
- Distance to the beam on the 200 gate seeds 20000-20199 for every model (the 9-episode look was on 3 seeds).
- The residual error split into a slow part (lag / offset along the fly's apparent motion) and a fast part (jitter).
- The policy's action against the rule tracker's action on the same observations.
- Counterfactual capture: the same trajectories scored with radius 1.25 / 2 / 3 / 5 / 10 mm and hold 0.05 / 0.10 / 0.15 s.
- Training logs: episode length and reward over training (captures during training), the actor's action standard deviation on visited states, and the same statistics with the stochastic policy.

## Scope
- `docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis/`: measurement scripts, per-episode rows, summary tables, a Korean result note.
- Reads models from `../FlyTracker-51/runs/g51/` (gitignored there; not copied into the repository).

## Out Of Scope
- Training anything, changing the environment, the reward or the aimer. A fix suggested by the result is a new issue with its own gate.
- Re-opening #51's verdicts. This is descriptive; no adopt / reject decision is taken here.
- The neural fly.

## Done Criteria
- [x] Measurement script and raw per-episode rows committed; re-run commands written down. (committed 2026-11-25)
- [x] Sanity check: counterfactual capture at 1.25 mm / 0.15 s compared with #51's gate files. (2026-11-25 21:00)
- [x] Each of the three explanations answered with numbers, or stated as not separable. (2026-11-25 21:10)
- [x] Result note in Korean; Current State updated. (2026-11-25 21:20)
- [x] `uv run pytest -q` still passes (no package code is meant to change). (2026-11-25 21:20, 220 passed)
- [x] PR merged; `AGENTS.md` pointer removed in the branch's last commit. (pointer removed 2026-12-01 in the merge of main; PR opened on the user's order)

## Current State
2026-12-01. DONE. The user ordered the merge ("지금 진행중인 거 말고 다 머지해봐", then chose #85 among the open branches). origin/main merged into the branch, pointer removed, registry row set to done. The diagnosis below is unchanged since 2026-11-25; the code it describes (#51 models) has not changed, later aimers (#88 on) are not covered.

2026-11-25 21:20. Measured and written up; nothing committed yet (waiting at the review gate). Result note (Korean): `85-chore-sac-alone-near-miss-diagnosis/result.md`. Tables: `.../data/`.

Answer: `sac-beam` learned to aim. It finds the fly in 1.4-1.7 s (baseline 3.4 s), matches the fly's angular rate, and sits at a median 3.0-3.8 mm. It fails because its rate command scatters by about ±25 °/s at any given aim error and reverses the error's direction on 84-88 % of steps (jitter), not because it lags (mean lag 0.2-0.3 mm, 0.5 ms). Scored with a 3 mm radius the same trajectories capture 158-185 of 200; with 5 mm, 192-196 in 2.4-3.0 s against the baseline's 4.8 s. Training saw almost no captures (`rollout/ep_len_mean` 500 throughout). Of the three explanations: precision yes (as scatter, not resolution), residual lag / offset no, no captures in training yes. Why the output scatters was not measured; it needs training.

Next (not started, each a new issue with a gate): an action scale fit for fine aiming (narrower range while visible, or incremental actions), a stronger action-change penalty, less exploration noise. The capture radius is not to be changed (the user, 2026-11-25).

Method note: the saved models are env version 5 (no fire action). They are run under version 6 with the fire action held off, so every episode lasts the full 10 s, and version 5's capture rule (15 consecutive physics steps inside the radius) is applied afterwards to the recorded beam distance. The rule fly's path does not depend on where the aimer points (its evasion looks at the turret's position only), so all aimers see the same fly per seed.

## Work Log
<!-- one `### <commit title>` per commit, written BEFORE the commit and staged with it -->

### chore: 정책 혼자 조종한 SAC 조준기가 빔 2~5 mm에서 멈추는 원인 재기 (#85)
> why: issue registered, branch and worktree created, this document seeded
#### Scope
Management doc, registry row, `AGENTS.md` pointer.
#### Changes
- Doc filled from the 2026-11-25 conversation: the first look at the published episodes, three explanations to tell apart, the measurements.
#### Verification
- `issue-start.mjs` created issue #85 (Type Task, label chore, assignee the user, Priority Medium), branch from `origin/main` @ ad6e9c6, worktree `FlyTracker-85`.
#### Notes
- Type chore and Priority Medium were chosen by the agent: measurement with no behaviour change; it blocks nothing but informs the next aimer.
- The session could not move into the new worktree (`EnterWorktree` accepts only `.claude/worktrees/`); it works there by absolute path.

### chore: SAC 조준기의 조준 상태를 seed 200개에서 재기 (#85)
> why: #51 judged the policy-alone conditions by capture count only; the cause needs the distance, the error's direction and the actions per step
#### Scope
`docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis/`: `measure_tracking.py`, `run_all.sh`, `analyze.py`, `response_curve.py`, `training_logs.py`, `data/`. No package code.
#### Changes
- `measure_tracking.py`: one aimer, seeds 20000-20199, 10 s each with the fire action held off; per step visibility, beam distance, error vector in the camera frame, fly's on-screen velocity, action, the rule tracker's action on the same observation, observed `target_rate` and `uv_fine`, the actor's mean and sd; per physics step visibility and beam distance. `--stochastic` samples actions as in training.
- `run_all.sh`: baseline, the 12 models of #51, and the three `sac-beam` models again with `--stochastic`.
- `analyze.py`: distance table, counterfactual capture (radius 1.25-10 mm x hold 0.05-0.15 s, version 5's rule applied to the trace), check against #51's gate files, lag / side / slow / fast split, action against the tracker, linear fit of the action. `response_curve.py`: correction by aim-error bin, error autocorrelation. `training_logs.py`: episode length, reward, entropy coefficient from tensorboard.
- `data/`: `tables.md`, `response.md`, `training-logs.md`, `episodes.csv` (3,200 rows), `capture-grid.csv`.
#### Verification
- Check against #51 (radius 1.25 mm, hold 0.15 s): baseline 198/198 captures, 200/200 seeds agree, mean time 4.858 s both; `sac-beam-assist` 193 / 194 / 198 as in #51; `sac-angle-assist` 39 / 57 / 32 against 39 / 56 / 32; `sac-beam` 6 / 4 / 6 against 10 / 7 / 4 with 193-196 of 200 seeds agreeing (different machine; near misses flip, as #72 noted).
- All 16 runs ended with exit code 0; no episode was captured (the script raises if one is).
- `uv run pytest -q`: 220 passed, after `uv sync --all-extras` and `npm ci` in `viewer`.
#### Notes
- The first two launches were stopped: one to add `obs_rate` / `obs_fine`, one because `xargs -L 1` joined lines ending in a blank; `run_all.sh` now uses a plain job loop. Leftover processes of this session were stopped by pid.
- A first `pytest` run reported 50 failures: after `uv sync --extra train` the worktree had no pytest, so the main checkout's (older package, no pyarrow) ran. Not a code problem. The measurement scripts imported this worktree's package (checked with `flytracker.__file__`).
- Per-step traces (`runs/d85/*.npz`, 110 MB) are not committed.

### docs: 정책 혼자 조종한 SAC 조준기가 실패한 원인 적기 (#85)
> why: the measurement answers the three explanations; the team reads Korean
#### Scope
`docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis/result.md`, this doc.
#### Changes
- `result.md`: conclusion, method and its check, distance, counterfactual capture, what the error is made of, the scatter of the command, verdict on the three explanations, the other conditions, limits, follow-up candidates, re-run commands.
#### Verification
- Every number in the note was read from `data/tables.md`, `data/response.md` or `data/training-logs.md`; the derived ones were recomputed (1.25 mm at 1.8 m = 0.040°; 10.7 °/s at 0.0375° = 285 /s; action-change penalty at 51 and 30 °/s = 0.0007 per step; beam penalty 3 mm to 1.25 mm = 0.008 per step).
- `ko-writing` `check.py`: no banned pattern, endings consistent; remaining warnings are the title's length and number density.
- Added after the user's questions (2026-11-25): section "조준을 고칠 방향" (the radius stays 1.25 mm; magnified observation but one action scale; angular-acceleration actions, a re-set action penalty, conditions to train separately) and section "발사 규칙" (what `RuleAimer.wants_fire` checks, that it looks at the current instant only, and `fire_timing.py` / `data/fire-timing.md`: a shot fired on entry into the radius would hit 59 % of the time for the baseline and 43-56 % for v1, 89 % after 0.16 s inside).
#### Notes
- No cold-reader pass.
- `fire_timing.py` uses the true beam distance, the rule an estimate from the observation; the traces were recorded with the fire action held off, so they give "would a shot fired here hit" for every instant, not what the rule did.
- The reading of why the output scatters (exploration noise, no capture signal) is an interpretation and is labelled so in the note.

### merge: main을 #85 branch에 합치고 pointer 지우기 (#85)
> why: the user ordered the merge of the finished branches
#### Scope
- `AGENTS.md` (pointer line of #85 removed), `docs/issues/README.md` (row done), this document.
#### Changes
- No measurement or script changed.
#### Verification
- Conflicts were only the pointer slot and the registry table; both resolved by keeping main's lines.
#### Notes
- The whole test suite was not rerun for this merge: the branch adds only files under `docs/issues/chore/85-.../`.

## Management Notes
### Follow-up Candidates
- The capture radius stays 1.25 mm: it is the laser beam's radius (the user, 2026-11-25). The radius sweep here is a diagnostic only. A training-time radius curriculum (5 mm down to 1.25 mm) needs the user's explicit permission.
- Action scale for fine aiming: the observation has a magnified `uv_fine`, the action has one ±180 °/s scale. A narrower action range while the fly is visible, or incremental (rate-change) actions.
- Stronger action-change penalty; lower entropy target.
- Which observation the scatter depends on (own rate, distance, yaw); checkpoints before 1,000,000 steps; the neural fly.
- `sac-angle-assist`: the policy cancels the tracker's error correction; why it learns that is open.
### References
- `docs/issues/feature/51-feature-sac-laser-training/gate.md` (the four conditions and their verdicts), `docs/issues/feature/49-feature-laser-beam-reward.md` (the log-distance penalty), `docs/issues/feature/72-feature-aimer-v1-sac-rule-trigger.md` (version 5 models under version 6).
