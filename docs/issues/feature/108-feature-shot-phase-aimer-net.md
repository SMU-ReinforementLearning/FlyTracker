# 108 쏘는 동안만 조준을 맡는 네트워크를 학습해 조준기 v2에 붙이기

## Document Relations
- Issue: #108
- Branch: `108-feature-shot-phase-aimer-net`
- Umbrella: (none)
- Status: in progress
- Related: #103 (fine-tuning v2 under version 7 loses captures; its branch is unmerged), #106 (commit b94f164 on branch `106-docs-env-aimer-work-summary`, the probe this issue starts from), #88 (aimer v2), #91 (environment version 7)

## Summary
Train a second network that turns the aimer only while a shot is on, keep aimer v2 frozen for everything else, and test whether the pair catches the startled fly of environment version 7 faster than v2 with the rule tracker in that place. The user proposed it on 2026-11-29 after the probe of #106: v2 with the rule tracker turning during a shot caught 549/600 in 4.233 s against v2's 506/600 in 4.852 s (rule fly, version 7, seeds 20000-20199, three v2 models; exploratory, no gate).

## Goal
- A way to train and to load such a pair: v2 aims and the rule fires as now; from the step that fires until the shot ends, the turn comes from the rule tracker plus a learned correction.
- A gated comparison under version 7 against two baselines: aimer v2 (0.843 / 4.851 s) and v2 with the rule tracker during the shot (the probe, to be re-measured in this branch as a frozen baseline).

## Scope
- `flytracker/wrappers.py`, `flytracker/players.py`: a wrapper and a player for the shot phase, in the way `FireOnly` and `FireOnlyPlayer` do it for firing.
- `scripts/train.py`: options to train it; the base model is copied into the run folder.
- Tests for the wrapper and the player.
- Gate document, training on vast.ai, measurement, verdict.
- README and viewer data for whatever is adopted (after the verdict).

## Out Of Scope
- Changing aimer v2, the capture rule (1.25 mm for 0.15 s), the shot length or the environment.
- The neural fly (reported only, as in #103).
- The open cause of #103 (why fine-tuning moves v2's actor).

## Done Criteria
- [ ] Wrapper, player and training option exist, with tests; a zero correction reproduces the probe's numbers.
- [ ] Gate document written before training; candidates trained; verdict written.
- [ ] If a candidate is adopted: README, viewer data and `published/issues/108.json`.

## Current State
2026-11-29 21:50 UTC — Issue, branch and worktree created with `issue-start` (base origin/main 5bd50ca); nothing committed yet (the seed commit waits for the user's review of this document, the registry row and the AGENTS.md pointer). The session is bound to another worktree (FlyTracker-79), so work here goes through script files in `runs/_ops108/` (gitignored) called by absolute path. `uv sync --extra train` is running for this worktree's own `.venv`.

Design chosen by the agent (the user said "진행해" to the proposal in chat):
- Base: a v2 run (`algo.fire` = "rule", accel control). Outside a shot its action goes to the environment unchanged.
- In a shot (the step whose action fires, and every step while `shot` > 0 in the observation) and while the fly is visible: turn = clip(rule tracker's turn + scale x policy action, -1, 1). This is the probe's definition with a correction added; a zero correction is the probe.
- The policy sees the environment's full observation (with `shot`), acts every step, and its action is ignored outside shots.
- The scale is not known. Before the gate is written, a calibration without training (random corrections at several scales on the probe's hybrid) picks scales at which random corrections do not destroy the shot; the gate declares that this was done and with which seeds.

v2 models: `C:\\Users\\neighbor\\Documents\\Code\\Github\\FlyTracker-88\\runs\\g88\\accel-pen-rule-s{0,1,2}\\2026-11-25_*` (gitignored there; sha256 in #106's `probe-shot-rule/output.txt`). An instance rented for #103 (63224210, 96 cores, about 45 threads in use) may host this issue's runs too; see #103's management document in the FlyTracker-103 worktree.

## Work Log
<!-- one `### <commit title>` per commit, written BEFORE the commit and staged with it -->

### chore: 쏘는 동안만 조준을 맡는 네트워크를 학습해 조준기 v2에 붙이기 (#108)
> why: issue registered, branch and worktree created, this document seeded
#### Scope
- This document, the registry row in `docs/issues/README.md`, the pointer line in `AGENTS.md`.
#### Changes
- Seeded by `issue-start`; Summary, Goal, Scope, Done Criteria and Current State filled from the conversation.
#### Verification
- None needed; no code.
#### Notes
- Priority High, labels enhancement and training, no parent.

## Management Notes
### Follow-up Candidates
### References
- Probe: commit b94f164, `docs/issues/docs/106-docs-env-aimer-work-summary/probe-shot-rule/`.
