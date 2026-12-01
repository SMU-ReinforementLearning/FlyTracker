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
2026-12-01 — MERGED TO MAIN SO FAR, issue open. The user ordered the merge of the open branches and chose this one ("#108 지금까지"). origin/main (with #103's second PR) is merged into the branch; `--net` and main's `--critic-net` / `--actor-net` / `--n-critics` now coexist and `--net` refuses to be combined with them. The pointer and the registry row stay because the issue continues. Still open: which follow-up to run, and the write-up of v2 + flee-rule as the next aimer (no published runs, so no `published/issues/108.json` is required yet).

2026-12-01 03:09 UTC — `gate-long.md` COMPLETE, nothing adopted by training. Best learned setting: gamma 0, 256,256 (0.852 / 4.860 s, level with v2 alone); every gamma above 0, and the 512 network, are worse; longer training does not close the gap to v2 + flee-rule (0.960 / 3.732 s). No instance is rented. Open for the user: what to try next (capture bonus, imitation start, telling the network the fly is fleeing) and whether to write up v2 + flee-rule as the next aimer (README, viewer data, `published/issues/108.json` not written). Nothing is pushed.

2026-11-30 14:54 UTC — PARTLY JUDGED, instance 63308744 STILL RUNNING AND COSTING: `gate-long.md` Verdict has the five 256,256 candidates (none passes; gamma 0 best at 0.852 / 4.860 s, longer training not shown to help on time, every gamma above 0 worse). The three `long15-g0-n512` runs were at 200,000 of 1,000,000 steps at 14:24 UTC, about 50 minutes per 50,000 steps. Next: when `/root/ft108l/state/RESULTS_READY` exists, `bash runs/_ops108/fetch4.sh` until FETCHED and CKPT COMPLETE, destroy the instance, check the gate files are unchanged (`git status`), `boot2.sh long15-g0-n512:v2-flee-rule`, `boot4.sh long15-g0-n512:long15-g0 long15-g0-n512:focus15-g0-n512`, fill the last Verdict section. Nothing is pushed.

2026-11-30 11:08 UTC — RUNNING on vast.ai instance 63308744 since 2026-11-30 10:57 UTC: the 18 runs of `gate-long.md` in `/root/ft108l` (script `remote_run_long.sh`, which also measures each model and packs). Status: `bash runs/_ops108/stat4.sh`. When `/root/ft108l/state/RESULTS_READY` exists: `bash runs/_ops108/fetch4.sh` repeatedly until FETCHED (resumable, 8 minutes per call; then CKPT COMPLETE for the checkpoints), only then `vastai destroy instance 63308744` and check `vastai show instances` is empty; then the bootstraps declared in `gate-long.md`, the Verdict, a commit. A session cron checks every 30 minutes and dies with the session. THE INSTANCE COSTS MONEY UNTIL DESTROYED. Nothing is pushed.

2026-11-30 10:48 UTC — DECLARED, not started: `gate-long.md` (18 runs, 1,000,000 steps each, position-error training with five values of gamma and the 512 network). Next: rent an instance (`runs/_ops108/offers.sh`, `runs/_ops103/rent.sh <offer>`, `runs/_ops108/target.sh <instance>`), `bash runs/_ops108/up4.sh`, read `/root/ft108l/state/setup.log` first, fetch when `/root/ft108l/state/RESULTS_READY` exists, destroy the instance only after the fetch verified. Nothing is pushed.

2026-11-30 09:10 UTC — ALL MEASURED, nothing adopted by training. `gate-takeover.md` Verdict: plain reward 0.000; position error with gamma 0 reaches 0.67-0.82 (network alone, from scratch); gamma 0.9 and the slow 512 network stay low. Best aimer: v2 + flee-rule 0.960 / 3.732 s on the gate seeds, 0.945 / 3.941 s on seeds 50000-50199 (confirmed, no training). No instance is rented. Models: `runs/g108t/`, `runs/g108f/` (gitignored, this worktree only). Open for the user: which follow-up to run (gamma in between, longer training, error + capture bonus, imitation start), and whether to write up v2 + flee-rule as the next aimer (README, viewer data, `published/issues/108.json` not written). Nothing is pushed.

2026-11-30 06:00 UTC — FETCHED and judged: the plain candidates `take5`, `take15` caught nothing (0.000), `gate-takeover.md` Verdict. Models in `runs/g108t/`. STILL RUNNING on instance 63239785: the focus set in `/root/ft108f` (18 runs done; `focus15-g0-n512` x3 at about 150,000 of 300,000 steps, roughly 25,000 steps per half hour while it shared cores). Next: when `/root/ft108f/state/RESULTS_READY` exists, `bash runs/_ops108/fetch3.sh`, destroy the instance, `bash runs/_ops108/boot2.sh` with the seven focus candidates, `shot_use.py`, the Verdict. A session cron (b997b4ac) checks every 30 minutes; it dies with the session.

2026-11-30 01:45 UTC — The focus set is now 7 conditions, 21 runs (`gate-takeover.md`, both "added" sections); `remote_run_focus.sh` starts all of them; `fetch3.sh` expects 21 models and 84 outputs.

2026-11-30 01:30 UTC — ADDED: four focus candidates (`gate-takeover.md`, "Candidates added"), 12 runs, to be started on the same instance 63239785 next to the six plain runs with `bash runs/_ops108/up3.sh` (folder `/root/ft108f`, script `remote_run_focus.sh`, runs dir `runs/g108f`); fetch with `runs/_ops108/fetch3.sh`. The plain runs at 250,000 steps: 0/3 in every evaluation. Destroy the instance only after BOTH fetches printed FETCHED.

2026-11-30 00:20 UTC — RUNNING: the 6 runs of `gate-takeover.md` on vast.ai instance **63239785** (Ryzen 9 9950X, 32 threads, about $0.16/h, bills until destroyed), bundle of commit cd8eeec in `/root/ft108`, script `remote_run_take.sh`. SSH target `runs/_ops108/ssh_target.txt`. Read `/root/ft108/state/setup.log` and `logs/` first. When `/root/ft108/state/RESULTS_READY` exists: `bash runs/_ops108/fetch2.sh` (6 models, 24 outputs; prints FETCHED), then `vastai destroy instance 63239785 -y` and check `vastai show instances`. Then bootstraps of `take5` against `gate/v2-shot-rule.csv` and of `take15` against `gate/v2-flee-rule.csv`, `shot_use.py`, the Verdict. CONFIRMED meanwhile: v2 + flee-rule 0.945 / 3.941 s against v2 + shot-rule 0.912 / 4.422 s on seeds 50000-50199, P 1.000; it is the best aimer measured under version 7 so far and involves no training.

2026-11-30 — NEW GATE `gate-takeover.md`: the user asked for a network that alone aims from 3 steps after firing (the first gate was a narrower thing, the agent's own reading). Candidates `take5` (window 3,5) and `take15` (3,15), 3 seeds, 1,000,000 steps, from scratch. New untrained baseline v2 + flee-rule 0.960 / 3.732 s on the gate seeds (v2 + shot-rule 0.915 / 4.233 s), confirmation on seeds 50000-50199 declared and not yet measured. Next: rent an instance, `bash runs/_ops108/up2.sh`, watch with `runs/_ops108/wait2.sh`, fetch with `runs/_ops108/fetch2.sh`, destroy the instance after FETCHED.

2026-11-30 — FOLLOW-UP MEASURED: on seeds 40000-40199 `shot005` 0.915 / 4.230 s against v2 + shot-rule 0.913 / 4.234 s, P 0.559 on capture; not distinguished, the verdict stands (`gate.md`, "Result of the follow-up").

2026-11-29 23:40 UTC — MEASURED, nothing adopted: no learned correction beats the rule tracker during the shot (`gate.md`, Verdict). `shot005` equals the baseline, `shot010` and `shot020` are worse. Models in `runs/g108/` (gitignored, only in this worktree), downloads in `runs/_download108/`. The instance is destroyed; entries below that say RUNNING or tell to destroy it are done. Open: the user's question whether the 256,256 network is too small (a 512,512,512 candidate was proposed and not started; it needs a new gate entry before it is measured), and what to do with v2 + shot-rule itself (it is confirmed better than v2; README, viewer data and `published/issues/108.json` are not written).

2026-11-29 22:06 UTC — INSTANCE OWNERSHIP CHANGED: the user put issue #103 on hold and its 24 runs were killed, so instance 63224210 now runs only this issue's 9 runs. `runs/_ops108/fetch.sh` still does not destroy it; after it prints FETCHED, destroy the instance by hand (`vastai destroy instance 63224210`) and confirm `vastai show instances` is empty. Do not run #103's `fetch_rem.sh`. Training evaluations at 75,000-100,000 steps (3 episodes each, not evidence): `shot005` 3/3 in all three seeds, `shot010` 1/3 to 3/3, `shot020` 0/3 to 1/3.

2026-11-29 22:00 UTC — CONFIRMED on unused seeds: v2 + shot-rule 0.913 / 4.234 s against v2 0.815 / 5.126 s, P 1.000 (`gate.md`, "Confirmation result"). RUNNING: the 9 training runs of `gate.md` on vast.ai instance **63224210** (rented for #103; this issue uses `/root/ft108`, its own venv, bundle of commit 4efcf52; setup: 66 tests passed, env 7, `flytracker` imported from `/root/ft108`; 9 training processes confirmed 21:48 UTC). SSH target: `../FlyTracker-103/runs/_ops103/ssh_target.txt`. Fetch with `bash runs/_ops108/fetch.sh` when `/root/ft108/state/RESULTS_READY` exists (verifies sha256, 9 models, 36 outputs, gate hashes; copies gate CSVs into `gate/`; does NOT destroy the instance, #103's `fetch_rem.sh` does when its own runs are done, so this fetch must come first). Then `bash runs/_ops108/boot.sh` for the bootstraps against v2 + shot-rule and v2. The timestamps of the entry below (22:30) were a guess; this entry's time is from the instance's clock.

2026-11-29 22:30 UTC — Code, tests and `gate.md` committed locally (three commits, none pushed; the user said "진행해" to starting this issue, and the agent reads the local commits as covered by that; push and PR are not). Next: measure the declared confirmation on seeds 40000-40199 (`runs/_ops108/confirm.sh`), upload the bundle to the instance rented for #103 (63224210, spare cores) into `/root/ft108` with its own venv, train the 9 runs, fetch before that instance is destroyed (#103's `fetch_rem.sh` destroys it: fetch this issue's results first or call it with `--keep`).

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

### feat: 쏘는 동안의 조준만 학습하는 wrapper와 player, 학습 옵션 넣기 (#108)
> why: the pair (v2 frozen, a network correcting the rule tracker's turn during a shot) needs a way to be trained, saved and loaded like any aimer
#### Scope
- `flytracker/wrappers.py`, `flytracker/players.py`, `scripts/train.py`, `tests/test_shot_aim.py`, `docs/issues/feature/108-feature-shot-phase-aimer-net/measure_shot.py`.
#### Changes
- `wrappers.py`: `shot_tracker`, `shot_turn` (in a shot and with the fly visible: rule tracker's turn + scale x correction; otherwise the base action), wrapper `ShotAim`, `make_env(shot_base=, shot_scale=)`.
- `players.py`: `ShotAimPlayer`; `load_opponent` reads `algo.shotBase` / `algo.shotScale` and loads the base from the run's `shot_base/`.
- `train.py`: `--shot-base <run>` and `--shot-scale S`; the base model is copied into the run folder.
- `measure_shot.py`: the pair without a trained network (zero correction, or random corrections for calibration), in `measure_v7.py`'s output format.
#### Verification
- `tests/test_shot_aim.py`: 7 passed (base action kept outside a shot and for an unseen fly, tracker plus correction inside, wrapper and player play the same episode, base reset, refused option mix).
- Whole suite: 294 passed, 1 skipped, 1 failed: `tests/test_viewer_attitude.py` needs `viewer/node_modules`, which this fresh worktree does not have (not touched by this change).
- Zero correction on v2 seed 0, seeds 20000-20199: 184/200, 4.182 s, equal to #106's probe.
- Smoke: 1,500 training steps with `--shot-base`, `--shot-scale 0.05`; run folder holds `shot_base/`, config has `shotBase` and `shotScale`, `measure_v7.py` loads and plays the saved pair.
#### Notes
- Firing stays with the rule; the pair's `Opponent.fire` is "rule" and its label ends in "+shot".

### docs: 쏘는 동안의 보정을 학습하는 실험의 gate 적기 (#108)
> why: the gate must exist before any candidate is trained
#### Scope
- `docs/issues/feature/108-feature-shot-phase-aimer-net/gate.md`, `gate/v2-shot-rule.csv`, `gate/models/v2-shot-rule-s{0,1,2}.csv`.
#### Changes
- Gate against v2 + shot-rule (0.915 / 4.233 s, frozen, sha256 in the gate); candidates `shot005`, `shot010`, `shot020` (scales 0.005, 0.01, 0.02), three seeds, 500,000 steps; a declared confirmation of the probe on unused seeds 40000-40199.
#### Verification
- Baseline files reproduce the probe: 0.920 / 4.182, 0.895 / 4.458, 0.930 / 4.060; pooled 0.915 / 4.233.
- Calibration on seeds 30000-30099 (random corrections; `runs/_ops108/calib.sh`, outputs in gitignored `runs/_diag108/calib/`): scale 0.01 costs 4-12 points of capture, 0.02 leaves 5-7%, 0.05 and above 0%.
#### Notes
- The calibration chose the scales and is described in the gate; it is not a gate measurement.

### docs: 쏠 때 규칙으로 조준하는 조합이 v2보다 낫다는 확인 측정 적기 (#108)
> why: the gate declared this confirmation before it was measured; the result is the first aimer better than v2 under version 7
#### Scope
- `gate.md` (section "Confirmation result"), `confirm/` (pooled and per-model CSVs, truth for seeds 40000-40199).
#### Changes
- v2 0.815 / 5.126 s, v2 + shot-rule 0.913 / 4.234 s on seeds 40000-40199; P 1.000 on time and on capture.
#### Verification
- `runs/_ops108/confirm.sh`: `measure_v7.py` for v2, `measure_shot.py` for the pair, `measure_v7.py mean`, `paired_bootstrap.py` with `--metric mae --lower-is-better`.
#### Notes
- The training candidates are still running; this section is not the gate's verdict.

### docs: 쏠 때의 보정을 SAC로 학습한 세 조건의 판정 적기 (#108)
> why: the gate's training candidates were measured; none beats the rule tracker during the shot
#### Scope
- `gate.md` (Verdict), `gate/` (pooled and per-model CSVs of the three candidates, beam reaction off, neural fly), `shot_use.py`, `use/` (9 JSON files).
#### Changes
- `shot005` 0.925 / 4.255 s (P 0.334 on time), `shot010` 0.872 / 4.797 s (P 0.000), `shot020` 0.660 / 6.441 s (P 0.000) against v2 + shot-rule 0.915 / 4.233 s. Nothing adopted.
- `shot_use.py`: records the network's output on the steps where `shot_turn` applies it.
#### Verification
- `runs/_ops108/fetch.sh`: sha256 of the archives and of the gate files, 9 models, 36 outputs. `runs/_ops108/boot.sh use`: summaries, paired bootstraps, the use files. Baseline hashes checked (6605bfcf..., 1a7fbb93...).
#### Notes
- Instance 63224210 was destroyed after the fetch; `vastai show instances` listed none.
- Not reviewed by a cold reader or a second agent.

### docs: shot005의 포획률을 새 seed로 다시 재는 기준 적기 (#108)
> why: the capture difference was seen after the gate's numbers; it needs a rule written before it is measured again
#### Scope
- `gate.md` (follow-up section).
#### Changes
- Rule: P >= 0.90 on `capture` against `confirm/v2-shot-rule.csv`, seeds 40000-40199, one look.
#### Verification
- Baseline hash taken from the file.
#### Notes
- Nothing measured in this commit.

### docs: shot005의 포획률을 새 seed로 다시 잰 결과 적기 (#108)
> why: the follow-up declared in gate.md was measured
#### Scope
- `gate.md` (result of the follow-up), `confirm/shot005.csv`, `confirm/models/shot005-s*.csv`.
#### Changes
- See `gate.md`, "Result of the follow-up".
#### Verification
- `runs/_ops108/confirm2.sh`: `measure_v7.py --seed 40000` for the three models, `measure_v7.py mean`, `paired_bootstrap.py` on `capture` and `time`; baseline hash checked.
#### Notes
- Not reviewed by a second reader.

### feat: 발사 3 step 뒤부터 네트워크가 혼자 조준하는 구간 넣기 (#108)
> why: the user asked for a network that aims at the fleeing fly; the first gate tested a small correction to the rule instead
#### Scope
- `flytracker/wrappers.py` (`Takeover`, `takeover_now`, `shot_turn(own=)`, `ShotAim(takeover=)`, `make_env(shot_takeover=)`), `flytracker/players.py` (`ShotAimPlayer(takeover=)`, `algo.shotTakeover`), `scripts/train.py` (`--shot-takeover START,STEPS`), `tests/test_shot_aim.py` (4 new tests), `measure_takeover.py`, `shot_use.py` (takeover steps), `gate-takeover.md`, `gate/v2-flee-rule.csv` and its three model files.
#### Changes
- From START steps after the firing step, for STEPS steps, the policy's output is the turn itself while the fly is visible. Runs without `shotTakeover` behave as before.
- New untrained baseline v2 + flee-rule (rule tracker through steps 3-17 after firing): 0.960 / 3.732 s on the gate seeds, to be confirmed on seeds 50000-50199.
#### Verification
- Whole suite: 297 passed, 1 skipped, 1 failed (`test_viewer_attitude`, needs `viewer/node_modules`, unrelated; same as before this change).
- `runs/_ops108/smoke2.sh`: 3,000-step training with `--shot-takeover 3,15`, `config.json` holds `shotTakeover`, `measure_v7.py` and `shot_use.py` load the model; `--shot-takeover` without `--shot-base` is refused.
- `runs/_ops108/calib2.sh`: rule in window `3,5` reproduces the calibration of `gate.md` (0.92, 0.93, 0.96).
#### Notes
- Committed on the user's order to launch the training while they are away ("학습 인스턴스 빌려서 걸어놔"); not reviewed by a second reader. The help text of `--shot-takeover` is Korean like the other options.

### docs: 규칙이 달아나는 0.3초 동안 조준을 잡는 조합의 확인 측정 적기 (#108)
> why: gate-takeover.md declared this confirmation before it was measured
#### Scope
- `gate-takeover.md` (Confirmation result), `confirm-flee/` (pooled and per-model CSVs, truth for seeds 50000-50199).
#### Changes
- v2 + shot-rule 0.912 / 4.422 s, v2 + flee-rule 0.945 / 3.941 s; P 1.000 on time, 0.998 on capture.
#### Verification
- `runs/_ops108/confirm3.sh`: `measure_shot.py` and `measure_takeover.py --takeover 3,15 --policy rule` with `--seed 50000`, `measure_v7.py mean`, `paired_bootstrap.py`.
#### Notes
- The six training runs are running; this section is not the gate's verdict.

### feat: 네트워크가 맡은 step만, 위치 오차만으로 학습하는 옵션 넣기 (#108)
> why: the plain takeover runs had not caught a fly at a quarter of their training; the user proposed to train on the position error instead of capture
#### Scope
- `flytracker/wrappers.py` (`ShotAim.peek`, `ShotFocus`, `make_env(shot_focus=)`), `scripts/train.py` (`--shot-focus`, training environment only, `algo.shotFocus`), `tests/test_shot_aim.py` (3 new tests), `gate-takeover.md` (four added candidates).
#### Changes
- With `--shot-focus` the learner's steps are the takeover steps only and the reward is the position error right after each of them. Evaluation environments are unchanged. Runs without the flag behave as before.
#### Verification
- `tests/test_shot_aim.py`: 14 passed (focus hands out only takeover steps; with the rule in the window it plays the same episode as the plain takeover player; refused without a takeover).
- `runs/_ops108/smoke3.sh 0 15000`: trains, `config.json` holds `shotFocus`, `gamma`, `shotTakeover`; the model loads in `shot_use.py`.
#### Notes
- The whole suite was not rerun after this change (it was run after the takeover change: 297 passed, 1 unrelated failure); only `tests/test_shot_aim.py` was.
- Not reviewed by a second reader; the user is away and asked for the runs to be started.

### feat: 새 모델의 네트워크 크기 옵션과 발사 후 모델의 조합 더 적기 (#108)
> why: the user asked for various combinations of a model before firing and a model after firing, and earlier whether 256,256 is too small
#### Scope
- `scripts/train.py` (`--net`, `algo.net`), `gate-takeover.md` (second added set: `focus18-g0`, `focus18-g9`, `focus15-g0-n512`).
#### Changes
- `--net 512,512,512` sets `policy_kwargs.net_arch` of a new model; refused with `--init-from`.
#### Verification
- `runs/_ops108/smoke4.sh`: 600-step training with `--net 512,512,512 --shot-takeover 0,18 --shot-focus`, the saved model's actor and critic have three layers of 512, `config.json` holds `net`.
#### Notes
- Not reviewed by a second reader.

### docs: 원래 보상으로 학습한 발사 후 네트워크 두 조건의 판정 적기 (#108)
> why: the six plain takeover runs finished and were measured
#### Scope
- `gate-takeover.md` (Verdict, plain candidates), `gate/take5.csv`, `gate/take15.csv`, their per-model and beam-reaction-off files.
#### Changes
- `take5` and `take15`: capture 0.000 in all six models; not adopted.
#### Verification
- `runs/_ops108/fetch2.sh` (sha256, 6 models, 24 outputs, gate hashes), `runs/_ops108/boot2.sh`.
#### Notes
- The focus runs are still on the instance (18 of 21 trained and measured there; the three 512-network runs are training). The instance is kept until `fetch3.sh` prints FETCHED.

### docs: 위치 오차로 학습한 발사 후 네트워크 일곱 조건의 판정 적기 (#108)
> why: the 21 focus runs finished and were measured
#### Scope
- `gate-takeover.md` (Verdict, focus candidates), `gate/focus*.csv` and their per-model and beam-reaction-off files, `use/` (output-use files of the new models).
#### Changes
- No candidate passes. Gamma 0: 0.670, 0.815, 0.818; gamma 0.9: 0.047-0.142; 512 network: 0.390. Baselines 0.915 and 0.960.
#### Verification
- `runs/_ops108/fetch3.sh` printed FETCHED (sha256 of the archives, 21 models, 84 outputs, gate hashes). `runs/_ops108/boot2.sh` with the seven candidates; `runs/_ops108/use2.sh`.
#### Notes
- The first download was cut by the local machine's memory guard after 10 minutes; the script's own process kept running and finished, and its sha256 check passed after the file was complete. A resume attempt by `pull.sh` wrote into the same file while that process was still downloading; the verified file is the one the script completed.
- Instance 63239785 destroyed after both fetches; `vastai show instances` listed none. The session cron was deleted.
- Not reviewed by a second reader.

### docs: 위치 오차 학습을 더 길게, gamma 여러 값으로 돌리는 gate 적기 (#108)
> why: the user chose the follow-up "1번 진행해. 더 길게 학습하고 gamma도 여러 개로"
#### Scope
- `gate-long.md` (new): six candidates, window `3,15`, 1,000,000 steps, gamma 0, 0.3, 0.5, 0.7, 0.9 with 256,256 and gamma 0 with 512,512,512; baseline v2 + flee-rule (frozen file); readings for "does longer help" and "does a gamma in between help" fixed before training.
#### Changes
- No code change; `--gamma`, `--net`, `--shot-focus`, `--shot-takeover` exist since f2e3c68.
#### Verification
- None yet; nothing is measured.
#### Notes
- Helpers (gitignored): `runs/_ops108/remote_run_long.sh`, `up4.sh`. Instance directory `/root/ft108l`, models to `runs/g108l/`.

### docs: 길게 돌리는 학습 18개를 instance에 올린 상태 적기 (#108)
> why: a later session must be able to fetch the runs and destroy the instance
#### Scope
- This document only (Current State).
#### Changes
- None in code or gate files.
#### Verification
- `/root/ft108l/state/setup.log` read first: torch 2.15.0+cpu, sb3 2.9.2, env 7, 73 tests passed, the three v2 model hashes printed. 18 training processes counted. At 11:07 UTC the 256,256 runs had passed 50,000 steps 10 minutes after the start (about 3.5 h for 1,000,000); the 512 runs had not reached 50,000 yet.
#### Notes
- Bundle built at e28f85a, tracked files clean. Instance 63308744 (Ryzen 9 7950X3D, 32 effective cores, about $0.27/h).

### docs: 길게 학습한 gamma 다섯 조건의 판정 적기 (#108)
> why: the 15 runs with the 256,256 network finished and were measured; the 512 runs need many more hours
#### Scope
- `gate-long.md` (Verdict, first part), `gate/long15-g{0,3,5,7,9}.csv`, their per-model and beam-reaction-off files.
#### Changes
- No candidate passes. gamma 0: 0.852 / 4.860 s (300,000 steps: 0.815 / 4.971 s, P 0.866 on time); 0.3: 0.740; 0.5: 0.768; 0.7: 0.698; 0.9: 0.237.
#### Verification
- `runs/_ops108/early4.sh` printed EARLY_FETCHED (archive hash and the per-file hashes taken on the instance). `runs/_ops108/boot2.sh` with the five candidates, `runs/_ops108/boot4.sh` for long against focus and gamma against gamma 0.
#### Notes
- The models are still only on the instance. `fetch4.sh` after RESULTS_READY brings them and must reproduce the same gate files.
- `shot_use.py` was not run on these models.
- Not reviewed by a second reader.

### docs: 길게 학습한 512 네트워크의 판정 적고 gate-long 마무리하기 (#108)
> why: the last three runs finished; everything was fetched and the instance destroyed
#### Scope
- `gate-long.md` (Verdict, 512 candidate and summary), `gate/long15-g0-n512.csv`, its per-model and beam-reaction-off files.
#### Changes
- `long15-g0-n512`: 0.668 / 6.498 s, does not pass; better than its 300,000-step version (P 1.000), worse than 256,256 at the same length (P 0.000).
#### Verification
- `runs/_ops108/fetch4.sh`: FETCHED and CKPT COMPLETE (sha256 of all four archives). `git status` after the fetch showed only the new 512 files, so the early-fetched files of the five other candidates are the final ones. `boot2.sh long15-g0-n512:v2-flee-rule`, `boot4.sh long15-g0-n512:long15-g0 long15-g0-n512:focus15-g0-n512`.
#### Notes
- Instance 63308744 destroyed after the fetch (about 16 h, about $4.3); `vastai show instances` listed none. The first `vastai destroy` call was aborted by its confirmation prompt and was repeated with the confirmation.
- Models in `runs/g108l/` (gitignored, this worktree only).
- Not reviewed by a second reader.

### merge: main을 #108 branch에 합치고 README에 발사 후 조준 옵션 적기 (#108)
> why: the user ordered the merge of the work so far
#### Scope
- Merge commit of origin/main; `scripts/train.py` (conflict in the argument list, both sides kept; error when `--net` meets `--critic-net`, `--actor-net` or `--n-critics`), `docs/issues/README.md` (both rows kept), `README.md` (one paragraph on `--shot-base`, `--shot-scale`, `--shot-takeover`, `--shot-focus`, `--net`, one on the result).
#### Changes
- No behaviour change for the commands used in the gates.
#### Verification
- Whole test suite on the merged tree: 300 passed, 1 skipped, 1 failed. The failure is `tests/test_viewer_attitude.py`, which runs node against `viewer/node_modules`; this worktree has no `viewer/node_modules`. The same test passed in the #103 worktree (288 passed there, on main's code before this branch). This branch does not touch `viewer/`.
#### Notes
- The combination error for `--net` has no unit test.
- Not reviewed by a second reader.

## Management Notes
### Follow-up Candidates
### References
- Probe: commit b94f164, `docs/issues/docs/106-docs-env-aimer-work-summary/probe-shot-rule/`.
