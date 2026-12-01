# 103 조준기 v2를 환경 버전 7에서 fine-tuning하기

## Document Relations
- Issue: #103
- Branch: `103-feature-aimer-v2-finetune-env7`
- Umbrella: (none)
- Status: in progress
- Follows: #101 (both gates rejected; diagnosis in `docs/issues/feature/101-feature-sac-aim-fire-env7/diagnosis.md`)

## Summary
Aimer v2 (trained under environment version 6) is trained further under version 7, where the rule fly is startled by the beam, and the result is gated against v2. #101 trained the same recipe from scratch under version 7 and got a worse aimer; its diagnosis reads that as "training never experienced a capture". A model that already captures should experience captures from the first episode, so this run is both the next attempt at a better aimer and the test of that reading.

## Goal
- `scripts/train.py` can continue training from an existing model.
- Three fine-tuned models (one per v2 model) measured under version 7 and gated against v2.
- The diagnosis of #101 confirmed or contradicted by the training curves of these runs.

## Scope
1. `scripts/train.py --init-from <run folder or .zip>`: load the model (networks, optimizers, entropy coefficient), keep training in the new environment with an empty replay buffer, steps counted from 0. `config.json` records `algo.initFrom` (run name and model sha256, no path). README paragraph.
2. Gate document written and committed before training: `v7-ft` against aimer v2 on `time`, rule fly, seeds 20000-20199, P >= 0.90, exclusions as in #101's Gate A.
3. Training on vast.ai: 3 runs, SAC, 500,000 steps, `--control accel --fire rule --reward action_change=1.0`, run k starts from v2's model of training seed k and uses `--seed k`.
4. Measuring: rule fly 200 episodes per model (gate), neural fly 60 episodes stimulus off and on (reported), beam reaction off (reported), training curves (episode length, reward).
5. After the verdict and its review: README, viewer data, published runs, `published/issues/103.json`.

## Out Of Scope
- Learning the fire decision (joint or fire-only). It is decided after this result.
- Changing the environment, the capture radius (1.25 mm) or the shot length (0.15 s).
- The neural fly's reaction to the beam (teammate's area).
- Tuning the fine-tuning length or other knobs on the gate's seeds.

## Done Criteria
- [ ] `--init-from` implemented; smoke run from a v2 model trains under version 7 and records `algo.initFrom`.
- [ ] Gate document complete above "Verdict" and committed before any fine-tuned model is measured.
- [ ] 3 runs trained; training curves kept.
- [ ] Gate measured; verdict written and reported to the user.
- [ ] README, viewer data, published runs and `published/issues/103.json` updated.
- [ ] `uv run pytest -q` and the viewer build pass.
- [ ] PR merged; `AGENTS.md` pointer removed in the branch's last commit.

## Current State
2026-12-01 — STILL ON HOLD, merged to main as a record. The user ordered the merge of everything but the work in progress and chose this branch among the open ones. Everything after PR #105 goes to main in a second PR: the verdicts of `gate-noise.md`, `gate-lr.md`, `gate-control.md`, `gate-mix.md` (nothing adopted, aimer v2 stays), the diagnosis, and the options and gate of the remedy experiment, which was NOT measured (`gate-remedy.md` Verdict). The issue stays open; the pointer and the registry row stay.

2026-11-29 22:06 UTC — ON HOLD by the user's order ("108에 집중하자. 나머진 꺼부러."). The 24 gate-remedy runs on vast.ai instance 63224210 were killed about 40 minutes in (marker `/root/ft/state/STOPPED`); nothing was measured, `gate-remedy.md` Verdict says so. The local watcher was stopped. The instance is still rented because issue #108's 9 runs use it (`/root/ft108`); #108's session destroys it after its fetch. Do NOT run `runs/_ops103/fetch_rem.sh` (there is nothing to fetch, and it would destroy the instance). The entries below that say RUNNING are superseded by this one. Open when the issue is resumed: the remedy gate (from zero), the wording fix in #101's `hard-env-from-scratch.md`, the wrap-up.

2026-11-29 21:50 UTC — SHARED INSTANCE: issue #108 (worktree `FlyTracker-108`, the user's go-ahead "진행해") trains 9 runs on the same instance 63224210 in `/root/ft108`. `fetch_rem.sh` destroys the instance: before running it, make sure #108's results were fetched (`bash ../FlyTracker-108/runs/_ops108/fetch.sh` prints "FETCHED"), or pass `--keep`. Progress at 21:50 UTC (24 minutes in), seed 0: `new256` 175,000 (evaluation 1 of 3 after release), `bc1` 150,000 (3 of 3), `bc10` 150,000 (2 of 3), `ens5` 100,000, `net512` 75,000, `net1024` and `cql1` 50,000, `scratch512` below 50,000. The larger critics, CQL and the from-scratch runs make about 20-35 steps per second, so the whole set needs roughly 8-10 hours (about $6); no failure markers.

2026-11-29 21:30 UTC (2026-11-30 06:30 KST) — RUNNING: vast.ai instance **63224210** (Greece, Threadripper PRO 9995WX, 96 cores / 192 threads, about $0.66/h, bills until destroyed) runs `runs/_ops103/remote_run_rem.sh` from the bundle of commit 6f9b66b (setup: 59 tests passed, torch 2.15.0+cpu, sb3 2.9.2, env 7, the three source models' sha256 as in the gate; 24 training processes confirmed, started 21:26 UTC). Local watcher: `bash runs/_ops103/wait_rem.sh` (background; ends at `RESULTS_READY` or `FAILED`). Then: `bash runs/_ops103/fetch_rem.sh` (verifies, expects 24 models and 96 outputs, copies gate CSVs to `gate-remedy/`, destroys the instance only when all checks pass), bootstraps against v2 for the eight candidates, training evaluations and curves, `departure.py` and `advantage.py` (reference 100,000, new 125,000) for the seven fine-tuning candidates, verdict in `gate-remedy.md`. Unpushed commits: 44202c9 ... 6f9b66b. If this session ends: the instance keeps billing; check `vastai show instances` and fetch or destroy.

2026-11-29 21:30 UTC — Mid-turn the user added: test the three remedies the agent had named as well ("이것도 다 실험해봐": hold the actor near v2, value unseen actions low as CQL does, more critics). The gate is therefore `gate-remedy.md` (not `gate-net.md` as the entry below says), eight candidates x three seeds = 24 runs: `new256`, `net512`, `net1024`, `ens5`, `bc1`, `bc10`, `cql1`, `scratch512`. New options in `scripts/train.py`: `--critic-net`, `--actor-net`, `--n-critics`, `--bc-weight`, `--cql-weight` (`algo.criticNet`, `actorNet`, `nCritics`, `bcWeight`, `cqlWeight`); with `--bc-weight` or `--cql-weight` SB3's `SAC.train` (2.9.2) is copied into a subclass with the two extra terms. Smoke (`runs/_ops103/smoke9.sh`, `smoke10.sh`, `smoke11.sh`): shapes and reload right, same seed gives the same fresh critic, actor untouched through the critic-only phase, weight 0 trains exactly as plain SAC (parameter difference 0.0), `--bc-weight 10` holds the noise-free action change at 0.04 where plain reaches 0.22 after 600 updates, wrong combinations refused, 288 tests passed. The anchor was first written on sampled actions and changed to noise-free actions before any gate run (on sampled actions it would also shrink the noise against the entropy target). Next: commit code and gate, `prepare.sh`, rent a many-core CPU instance (`offers_big.sh`; first choice Threadripper PRO 9995WX, 96 cores, about $0.66/h), `up_rem.sh`, read `state/setup.log` first, confirm 24 training processes. Fetch later with `fetch_rem.sh` (expects 24 models, 96 outputs). Also from the user, same turn: commit b94f164 on branch `106-docs-env-aimer-work-summary` (another session) measured v2 with the rule tracker turning during a shot: 549/600, 4.233 s against v2's 506/600, 4.852 s (exploratory, P 1.000); the user proposes a separate network for the shot phase. Not started here; answered in chat, to be decided as its own issue or gate.

2026-11-29 20:20 UTC — The user: "지금까지 실험과 결론 문서화해서 커밋해놔. 그리고 네트워크 키워서 실험 돌려. gpu나 cpu 좋은 거 빌려서". Read as approval of: the commit of Follow-up 5, a new option for the network size, a new gate (`gate-net.md`) committed before training, and renting one instance. Order: (1) commit Follow-up 5 and `advantage.py`; (2) `--critic-net` in `scripts/train.py` with a smoke run and the tests; (3) `gate-net.md`; (4) rent, upload, check the setup log first, confirm training started. No push.

2026-11-29 20:05 UTC — MEASURED `advantage.py` on 6 runs (about 20 minutes); written as Follow-up 5 in `diagnosis.md`, UNCOMMITTED with `diagnosis/advantage.py` and this document (the user asked to check, not to commit). Near the fly under version 7 the critic at 125,000 promises +0.03..+0.11 for the new actions and they really lose (mean -2.4..-2.8 over 25 actions, captures 0.97->0.86, 0.65->0.51, 0.88->0.69); the mirrored actions lose about as much, and promise and real gain are uncorrelated. With the beam reaction off the critic is no better at ranking, but 25 changed actions never cost a capture. Reading: the critic cannot tell nearby actions apart in either environment; version 7 makes that costly. Declared outcome: support for "promise positive, real negative under version 7", and by the mirror rule "any change hurts and the critic does not see it". Next step is the user's: close #103 with this as the stated cause-so-far, or test a remedy (it would need a new gate).

2026-11-29 19:40 UTC (2026-11-30 04:40 KST, by `date -u`; the "20:00 UTC" of the entry below was the agent's guess and is about an hour late) — The user asked to check the agent's next reading ("확인해봐"): the critic misjudges which action is better near the fly under version 7. No training, local only. New script `diagnosis/advantage.py`: on states the reference actor (checkpoint 100,000 = v2) visits, the environment is copied and two branches are played without sampling noise, (a) the reference throughout, (b) the checkpoint-125,000 actor for h steps (h = 1, 5, 25) and the reference afterwards; the difference of the discounted returns is the real gain of the new actions. It is set against the critic's promise `Q(s, a_new) - Q(s, a_ref)` of the critics at 100,000 and 125,000, per band (near / far / lost). Runs: `g99-ft` seeds 0-2 (version 7) and `v6-ft-min` seeds 0-2 (beam reaction off) as the control. Reading declared before measuring: the agent's reading is supported if, under version 7 near the fly, the critic promises a gain (mean > 0) where the real gain is negative, and the control does not show that; it is not supported if the real gain of the new actions near the fly is not negative, or if the critic also sees it as a loss. Result goes to `diagnosis.md` as Follow-up 5. Added after a smoke run of 2 episodes of `g99-ft` seed 0 (64 branch points; it showed the real gain is negative for most points in every band while both critics promise a small gain, and that one changed action can flip a later capture, mean far below median): a mirror branch, the action `2 * a_ref - a_new` for the same h steps. The reference rollouts mostly capture, so any change may lose; if the new actions lose no less than the mirrored ones, the critic's direction carries no information there ("any change hurts and the critic does not see it"); if they lose clearly less, the direction is partly right and the loss is the size of the move. The smoke numbers are not part of the result. RUNNING locally in the background: `bash runs/_ops103/adv.sh` (6 processes, 20 episodes each, outputs `runs/_diag103/advantage/<run>.json` and `.log`).

2026-11-29 20:00 UTC (2026-11-30 05:00 KST) — MEASURED `gate-mix.md`; verdict written. Instance 63203256 destroyed, `vastai show instances` empty. All three rejected (P 0.000): `mix75` 0.488 / 7.419, `mix50` 0.398 / 7.713, `mix25` 0.447 / 7.602. Declared reading: the gap shrinks for `mix50` and `mix25` (-6.7..-8.0, -4.9..-6.3 against -11.5..-12.7), no candidate keeps capturing, the actor moves 0.15-0.59 near the fly at 125,000 for every weight -> the agent's reading (critic level pulls the actor away) is NOT supported. Open: why the actor leaves v2's actions near the fly under version 7. No instance rented, no next experiment declared; next step to be chosen with the user (continue the search, or close #103 with "v2 stays" and the PR). Dates: the entries below that say "2026-11-30 (UTC)", "03:00 UTC", "03:10 UTC" were written on 2026-11-29 between 17:30 and 18:10 UTC (KST written as UTC); fixed in `gate-mix.md`, `diagnosis.md`, `gate-control.md`. Local: `runs/g103x/`, `runs/_download103x/`, `runs/_diag103/departure/mix-*.json`.

2026-11-29 18:00 UTC (2026-11-30 03:00 KST) — RUNNING: vast.ai instance **63203256** (Texas, Ryzen 9 9950X, 16 cores / 32 threads, about $0.20/h, bills until destroyed) runs `runs/_ops103/remote_run_mix.sh` from the bundle of commit aa009c8 (setup: 59 tests passed, env 7; `criticMinWeight` 0.25 / 0.5 / 0.75 in three configs each; nine training processes). Fetch with `bash runs/_ops103/fetch_mix.sh` when `/root/ft/state/RESULTS_READY` exists (verifies, copies gate CSVs to `gate-mix/`, destroys the instance when all checks pass). Then: bootstraps against v2 (and `g99-ft`, `mean-ft-c`), `evals_mix.sh`, curves, `departure.py` (reference 100,000; steps 100000,125000,500000) per `gate-mix.md`. Unpushed commits: 44202c9 ... aa009c8 (14). Date slip to fix with the verdict commit: the entries below marked "2026-11-30 (UTC)" / "03:00 UTC" / "03:10 UTC", and the "2026-11-30 (UTC)" lines in `gate-mix.md`, `diagnosis.md` Follow-up 4 and the Correction in `gate-control.md`, were written on 2026-11-29 between 17:30 and 18:00 UTC (the agent wrote KST as UTC).

2026-11-30 03:10 UTC — `gate-mix.md` written before training: `mix75`, `mix50`, `mix25` (`--critic-min-weight` 0.75 / 0.5 / 0.25, `g99-ft`'s command, version 7, seeds 0-2), gate on time against v2, declared reading of the hypothesis (gap shrinks / actor stays / keeps capturing). Helpers: `remote_run_mix.sh` (runs dir `runs/g103x`), `fetch_mix.sh` (download dir `runs/_download103x`, gate CSVs to `gate-mix/`), `up_mix.sh`, `evals_mix.sh`.

2026-11-30 03:00 UTC — `--critic-min-weight` added to `scripts/train.py` and the README. Smoke (`runs/_ops103/smoke8.sh`, 1,600 steps): weight 1 gives the same critic parameters as the default (max difference 0.0), weight 0 the same as `--critic-target mean` (0.0), weight 0.5 differs from both; combining it with `--critic-target mean` is refused; `pytest -q` 288 passed. Diagnosis written up and committed (27ff201) on the user's order ("지금까지 실험과 결론 문서화해서 커밋도 해놔").

2026-11-30 (UTC), plan — The user chose to test the reading ("1번으로 진행해"): train under version 7 with a critic target between the minimum and the mean. Steps: `--critic-min-weight W` in `scripts/train.py` (target = W x minimum + (1 - W) x mean of the two critics; recorded as `algo.criticMinWeight`), smoke test, `gate-mix.md` written before training, commit, rented instance, three weights x three seeds with `g99-ft`'s command.

2026-11-30 (UTC), later — No-training comparison of `g99-ft` (version 7) and `v6-ft-min` (beam reaction off), ordered by the user ("해봐"). NOT committed. Post hoc, 60 episodes per row (`runs/_ops103/beh_pair.sh` -> `runs/_diag103/behaviour-pair/`) and 20 episodes for `departure.py` (`dep_pair.sh` -> `runs/_diag103/departure/pair-*.json`). Seeds 0, 1, 2 in each list:
- Fine-tuning under version 7 makes the policy worse on SAC's own objective, not only on the gate metric: return with sampling noise, checkpoint 100,000 (= v2) -> 500,000: -16.0 -> -34.1, -21.8 -> -38.9, -17.1 -> -26.5 (discounted from the first step -8.4 -> -10.5, -9.0 -> -10.8, -8.6 -> -9.6). With the reaction off: -12.0 -> -8.4, -5.3 -> -9.0, -5.3 -> -3.8. So this is a learning failure, not a mismatch between the training objective and the measurement.
- Where the actor went under version 7: farther from the fly. Beam-distance term of the return -4.6 -> -12.6, -11.3 -> -17.2, -8.7 -> -11.7; share of steps with the fly alarmed 0.29 -> 0.15, 0.37 -> 0.13, 0.36 -> 0.39; capture with noise 0.85 -> 0.40, 0.42 -> 0.03, 0.65 -> 0.15. Action change near the fly 0.16-0.37 (0.03-0.09 with the reaction off).
- The critic at release is far more pessimistic under version 7, most of all near the fly: value of v2's own actions minus v2's measured return, near / lost: -11.5 / -5.4, -12.7 / -8.8, -12.2 / -7.9 (reaction off: -2.6 / -2.1, -5.9 / -8.6, -3.4 / -6.7). It stays there to the end (-9.0 to -12.9 near). Sampling noise explains only a small part: v2's return with noise is 0.1 to 1.0 lower than without (discounted).
- Sampling noise costs v2 captures only under version 7: 0.85 / 0.42 / 0.65 with noise against 0.85 / 0.73 / 0.85 without (grazes 6.4 / 12.1 / 9.4 against 5.5 / 6.4 / 6.6); with the reaction off 0.93 / 1.00 / 0.98 both ways.
- Agent's reading (untested): under version 7 the default (minimum) critic target undervalues the states near the fly, where the outcome is most random (graze -> startle, or capture), so the actor is told that keeping away is better and the captures go. The mean target errs the other way (`gate-control.md`, post hoc). A test would need training (for example a critic target between the two, or a larger critic ensemble); none is declared.

2026-11-30 (UTC) — Verdict committed (647473a) on the user's order ("진행해. 커밋도 해"). The ordered follow-up run was NOT started: while writing its gate document the agent found that it already exists as `g99-ft` in `gate-gamma.md` (configs differ only in `evade_laser` and an explicit default gamma), 0.395 / 7.754 under version 7. The agent's earlier statement to the user that this condition had never been run was wrong; corrected in `gate-control.md` ("Correction") and reported. Combined reading: default critic target keeps v2 in version 6 (0.973) and loses captures under version 7 (0.395), so for the sound procedure the loss comes from version 7's change; the mean target breaks v2 in both. Open: why training under version 7 pulls v2 away; next experiment to be chosen with the user. No instance is rented.

2026-11-29 17:20 UTC (2026-11-30 02:20 KST) — MEASURED, verdict written in `gate-control.md`, NOT committed (the verdict commit waits for the user's review). Instance 63178740 destroyed, `vastai show instances` empty. Result: `v2-noevade.csv` reproduces 0.982 / 2.611 (sha256 de0ab4a9…). Control with the beam reaction off: `v6-ft-min` 0.973 / 2.683 (0.955, 0.975, 0.990) = keeps the aimer; `v6-ft-mean` 0.345 / 7.342 (0.040, 0.000, 0.995) = breaks the aimer. So `--critic-target mean` (my option, on in all 18 runs of gate-mean/noise/lr and in `crit-ft`) is part of the fault, and those rejects cannot be read as a statement about version 7. `crit-ft` rejected (0.195 / 9.008, P 0.000; 0 of 3 at 325,000 in all runs). Reported: `v6-ft-min` under version 7 pooled 0.780 / 5.291 (models 0.845, 0.585, 0.910). Next (needs a new gate doc and the user's go-ahead): `v6-ft-min`'s command under version 7 (no `--no-beam-reaction`, default critic target). Local: `runs/g103c/`, `runs/_download103c/`, `runs/_diag103/departure/ctl-*.json`; helpers `boot_ctl.sh`, `curves_ctl.sh`, `dep_ctl.sh`, `evals_ctl.sh`.

2026-11-29 14:00 UTC (23:00 KST) — (finished, see above) vast.ai instance **63178740** (California, EPYC 9654, 48 effective cores, about $0.56/h, bills until destroyed) runs `runs/_ops103/remote_run_ctl.sh` from the bundle of commit 0fd5f50 (setup: 59 tests passed; `evade_laser` false in the six `v6-ft-*` configs, true in the three `crit-ft`). Nine runs of `gate-control.md` plus v2 measured with the beam reaction off (`outv2/`, pooled to `gate/v2-noevade.csv`). Archives `/root/runs-g103c.tgz`, `measure.tgz`, `state-logs.tgz`. Helpers: `steps_lr.sh` (progress, generic), `fetch_ctl.sh` (download to `runs/_download103c`, verify, copy gate CSVs to `gate-control/`, destroy when all checks pass; sed-derived, untested), `evals_ctl.sh`. Not written yet: `boot_ctl.sh` (v6 conditions: `gate-control/noevade-<cond>.csv` against `gate-control/v2-noevade.csv`; `crit-ft.csv` against v2's version-7 file and `gate-mean/mean-ft-c.csv`), curves, `departure.py` (v6 runs: add `--no-beam-reaction`-equivalent env from the run's config; `crit-ft`: reference step 300000). First check: v2 seed 0 with the reaction off 0.965 / 2.851 (pooled must give 0.982 / 2.611). `crit-ft` (700,000 steps) ends last, expected about 3 h after start. Unpushed commits: 44202c9, afda7d9, 885d1a3, 6ac59b8, 9a0413b, cd45011, 0fd5f50.

2026-11-29 12:20 UTC (21:20 KST) — The user questioned whether "fine-tuning cannot beat v2" is an artefact of my setup ("너가 뭔 실험조건 설정을 잘못해서 나온 결론으로 안된다고만 하고 있는 거 아니야?"), then ordered "커밋하고 다 진행해봐": the gate-lr verdict is committed (9a0413b) and the control experiment is approved, including the code change and a rented instance. What had never been checked: (1) the same fine-tuning procedure in v2's own environment (version 6, beam reaction off) — if captures fall there too, the procedure is at fault, not version 7; (2) the critic is far off when the actor is released (underestimates v2's return near the fly by 3.4-4.8 while its promised gains are 0.01-0.07). Plan: `--no-beam-reaction` env option, then `gate-control.md` with `v6-ft-mean`, `v6-ft-min` (procedure control in version 6) and `crit-ft` (version 7, critic-only phase 250,000 steps), three seeds each, on a rented instance.

2026-11-29 11:45 UTC (20:45 KST) — gate-lr MEASURED, verdict written in `gate-lr.md` (committed later as 9a0413b). All three reject (P 0.000 on time and capture): `lr10-ft` 0.543 / 7.099, `lr30-ft` 0.273 / 8.600, `lr300-ft` 0.472 / 7.367 against v2 0.843 / 4.851 and control `mean-ft-c` 0.407 / 7.757. Declared readings: hypothesis undecided (only `lr300-ft` survives at 125k; no condition keeps capturing by the episode-length rule). Instance 63153068 destroyed after all checks passed (9 models, 36 outputs); `vastai show instances` is empty. Uncommitted files: `gate-lr.md` Verdict, `gate-lr/` (3 pooled + 9 per-model CSVs), this doc. Local results: `runs/g103l/`, `runs/_download103l/`, `runs/_diag103/departure/lr-*.json`. New helpers: `boot_lr.sh`, `curves_lr.sh`, `evals_lr.sh`, `dep_lr.sh`. The entry below is history.

2026-11-29 10:03 UTC (19:03 KST) — (ended) vast.ai instance **63153068** (South Carolina, Ryzen 9 9950X, 16 cores / 32 threads, about $0.37/h, bills until destroyed) runs `runs/_ops103/remote_run_lr.sh` from the bundle of commit 6ac59b8 (setup: 59 tests passed, source sha256 equal the gate's; `actorLr` 3e-05 / 1e-05 / 1e-06 confirmed in the nine `config.json`). Nine runs of `gate-lr.md`, each measures itself when training ends; markers in `/root/ft/state/`, archives `/root/runs-g103l.tgz`, `measure.tgz`, `state-logs.tgz`. Helpers: `steps_lr.sh` (progress), `inst.sh`, `fetch_lr.sh` (download to `runs/_download103l`, verify, copy gate CSVs to `gate-lr/`, destroy when all checks pass; sed-derived, untested), `rsh.sh`, `rent.sh`, `offers.sh`. Not written yet: `boot_lr.sh` (derive from `boot_noise.sh`: three conditions, control `gate-mean/mean-ft-c.csv`). No background wait task is running locally (the last one was killed by the harness for low memory); check by hand with `steps_lr.sh`. `vastai show instances` must list only 63153068.

2026-11-29 (UTC) — user ordered: document and commit the conclusion (done, afda7d9), then run the next experiment on a good rented instance, not the laptop ("먼저 이 결론과 그 증거, 진행한 실험 문서화해서 커밋하고, 다음 실험은 노트북 말고, 좋은 인스턴스 빌려서 진행해"). Read as approval of the option commit, the gate commit and renting; the verdict commit goes through review. Next experiment: `gate-lr.md` — `mean-ft-c` plus `--actor-lr` 3e-5 / 1e-5 / 1e-6 (`lr10-ft`, `lr30-ft`, `lr300-ft`), 3 seeds, 9 runs of 500,000 steps. Option `--actor-lr` added (smoke `runs/_ops103/smoke6.sh`: saved actor lr 1e-5, critic 3e-4; 288 tests passed). Option committed as 885d1a3; the bundle for the instance is built from the gate-doc commit that follows it. Helpers to derive from the noise ones: `remote_run_lr.sh` (runs dir `runs/g103l`, archive `/root/runs-g103l.tgz`), `up_lr.sh`, `steps_lr.sh`, `fetch_lr.sh`, `boot_lr.sh`.

2026-11-28 21:55 UTC (11-29 06:55 KST) — first-departure analysis DONE (uncommitted: `diagnosis/departure.py`, `diagnosis/hybrid.py`; not yet written into `diagnosis.md`). Dense run `runs/_diag103/dense/` finished (130,000 steps, checkpoint every 1,000; single run, seed 0). Measured (`runs/_ops103/dep_dense.sh 100000 122000 dense-ft-c-s0`, `hyb.sh 101000 20`; deterministic rollouts, 10-20 episodes from seed 20000):
- The captures are lost within the **first 1,000 actor-update steps**: capture 0.9 at step 100,000, 0.1 at 101,000, 0.0-0.2 through 122,000.
- At 101,000 the actor's action differs from v2's by 0.128 (near: beam within 5 mm), 0.274 (far), 0.620 (lost) of the action range; action std near the fly 0.054 -> 0.082.
- Hybrid policies at 101,000 (new actor only in the named band, v2 elsewhere): none 0.90, near 0.05, far 0.80, lost 0.85, near+far 0.00, all 0.05. **The near-fly change alone removes the captures; the large change in lost states is harmless.**
- The critic promised almost nothing for the move: Q(own action) - Q(v2's action) is 0.04-0.07 at 101,000, while the real start return fell from -9.9 to -11.4. The critic's value of the start state then drifts up (q0 -9.7 -> -5.8 at 122,000) while the real return stays at about -13.
- Reading (mine, not tested): near the fly v2's training actions have std 0.054, so the critic trained on v2's data has no information 0.13 away; its slope there is noise, and Adam moves the actor at the full learning rate whatever the slope's size. Capturing needs precision the critic cannot see. Candidate tests, none run: a much smaller actor learning rate; a penalty for leaving v2's action near the fly; wider action noise while the critic alone is trained.

2026-11-28 21:10 UTC (11-29 06:10 KST) — user ordered ("진행해봐") a close look at the first departure in fine-tuning. Not a gate, no adoption decision. Local run `runs/_ops103/dense.sh`: the `mean-ft-c` seed 0 command again (v2 seed 0, warm-up 50,000, critic-only 50,000, mean target) with `--steps 130000 --eval-every 1000 --eval-episodes 1`, so a checkpoint every 1,000 steps across the first 30,000 actor-update steps; output `runs/_diag103/dense/` (gitignored). Then a script under `diagnosis/` measures per checkpoint: capture (deterministic), where the actor's action changed against v2 (near the fly / far / lost), and the critic's value of the start states against the measured return. The gate-noise verdict above is still uncommitted.

2026-11-28 20:40 UTC (11-29 05:40 KST) — gate-noise MEASURED, verdict written in `gate-noise.md`, **uncommitted, waiting for the user's review** (also uncommitted: `gate-noise/` CSVs). All six gates reject (P 0.000 on time and capture); every candidate is worse than its control (`ent-scratch` 0.378 / 8.063, `cap-scratch` 0.130 / 9.282, `entcap-scratch` 0.057 / 9.715 against `mean-scratch` 0.578 / 6.635; `ent-ft` 0.303, `cap-ft` 0.190, `entcap-ft` 0.182 against `mean-ft-c` 0.407). No declared reading supported: the noise and reward explanations of Follow-up 2 are wrong as causes. Aimer v2 stays. Instance 63039799 destroyed after all checks passed by `fetch_noise.sh`; `inst.sh` printed no instance afterwards. The local wait task was killed by the harness for low memory at about 19:40 UTC and was not restarted; the results were fetched by hand on the user's "확인해봐". Models and logs: `runs/g103n/`, `runs/_download103n/` (gitignored). Helpers added: `boot_noise.sh`, `curves_noise.sh`, `beh_noise.sh`, `permodel_noise.sh`; behaviour outputs `runs/_diag103/behaviour-noise/`. Not done: `diagnosis.md` has no Follow-up 3 for this result; neural-fly outputs not tabulated; the 21-of-21 first departure in fine-tuning is unexplained.

2026-11-28 15:38 UTC (11-29 00:38 KST) — RUNNING: vast.ai instance **63039799** (United Kingdom, EPYC 7K62, 48 effective cores, about $0.25/h, bills until destroyed) runs `runs/_ops103/remote_run_noise.sh` from the bundle of commit 25102f2 (setup: 59 tests passed, torch 2.15.0+cpu, sb3 2.9.2, gymnasium 1.4.0, numpy 2.4.6, env 7; source sha256 equal the gate's). 18 runs of `gate-noise.md`, each measures itself when its training ends; markers in `/root/ft/state/`, archives `/root/runs-g103n.tgz`, `measure.tgz`, `state-logs.tgz`. Helpers: `steps_noise.sh` (progress), `inst.sh` (instances), `fetch_noise.sh` (download, verify, copy gate CSVs to `gate-noise/`, destroy when all checks pass; derived by sed from `fetch_mean.sh`, untested), `rsh.sh`. No `boot_noise.sh` yet: derive from `boot_mean.sh` (six conditions, G=`gate-noise`, plus each candidate against its control in `gate-mean/`). Three other instances (63038214, 63038694, 63039809) were rented and destroyed within minutes because they hung while loading; `vastai show instances` must list only 63039799. Expected end: fine-tuning about 3 h, scratch about 6 h after start, then measurement. First check 15:41 UTC: 18 training processes, fine-tuning evaluations 3/3 at steps 0, 25,000, 50,000 (warm-up).

Merge ordered while this run is in flight ("직전 실험과 분석 결과도 머지해놔"): the branch as it stands (options, gates 1-3 with verdicts, diagnosis, behaviour analysis, `gate-noise.md` without a verdict) goes to main by a PR that says `Refs #103`, not `Closes`, so the issue stays open. The `AGENTS.md` pointer and the registry row stay ("in progress"): the work is not finished. No viewer data, published runs or `published/issues/103.json` in that PR; they come with the final PR once `gate-noise.md` has its verdict. After the squash merge, continue on this same branch after `git merge origin/main` (same content, so no conflict), never a force push.

Order that led here (about 15:10 UTC): user ordered an overnight run of both fixes and their combination ("둘 다 진행해봐. 둘 다 적용한 것도 ... 인스턴스 여러 개 빌려도 돼"). Plan: new option `--target-entropy` (noise side), `--reward capture=50` (reward side, option exists), both; each from scratch (1M steps) and from v2 (500k, warm-up 50k + critic-only 50k), mean critic target, 3 seeds = 18 runs; gate doc `gate-noise.md` written and committed before training. Read as approval of the option and gate commits and of renting; verdict commits still go through review.
- Option `--target-entropy` done (smoke `runs/_ops103/smoke5.sh`, 288 tests passed). `gate-noise.md` written; next: bundle from the gate commit, rent, start `remote_run_noise.sh` (runs dir `runs/g103n`, archive `/root/runs-g103n.tgz`).

2026-11-28 14:50 UTC (23:50 KST) — gate-mean MEASURED, verdict written in `gate-mean.md` and committed after the user's "직전 실험과 분석 결과도 머지해놔" (read as the full chain for this branch: commit, push, PR, squash merge of the gate-mean verdict and the behaviour analysis). Both gates reject (`mean-ft` 0.218 / 8.831 s, `mean-scratch` 0.578 / 6.635 s against v2 0.843 / 4.851 s, P 0.000); all three declared readings came out as "loses captures" / "prediction failed". Aimer v2 stays. Instance 62995570 destroyed after all checks passed (`vastai show instances`: none). Models and logs: `runs/g103m/`, `runs/_download103m/` (gitignored, this worktree only). Not done: `diagnosis.md` and #101's `hard-env-from-scratch.md` still describe the min target as the cause; update them after review (min undervalues, mean overvalues once the actor moves, neither keeps the captures; cause open). Post hoc helper: `runs/_ops103/boot_mean_posthoc.sh`.
- 2026-11-28 15:00 UTC — user asked to analyse what the problem is. No training. New script `diagnosis/behaviour.py` (uncommitted): what the policies do after the collapse (time by beam-distance band, shots, reward by term, reward before/after a graze) and a counterfactual, v2's aim with the fire rule switched off, to see whether shooting pays under the reward as SAC sees it (discount 0.99). Helper `runs/_ops103/beh.sh`, outputs `runs/_diag103/behaviour/`.
- Findings of `behaviour.py` (20-40 episodes from seed 20000, single runs, not yet written into `diagnosis.md`; v2 = `step_0000000.zip` of `mean-ft-sK`):
  1. The start-state return SAC optimises is mostly the `lost` term (search before the fly is in view): v2 s0 sampled G0 -8.4 = lost -7.6, beam -1.4, time -0.8, action -0.2, capture +1.6. The capture bonus is 10 but arrives late and discounted.
  2. v2's aim with the fire rule off (no shot, no startle, no capture): G0 -10.2 against -8.4 (s0), -9.4 against -9.05 (s1). Shooting pays 0.35-1.8 in G0, all of it the capture term. The critic errors measured earlier are 5-10.
  3. Per-step reward in the 25 steps before a grazing shot and after it: no worse after (-0.043 against -0.035 for v2). A graze costs nothing in the shaping terms; its only cost is the capture that did not happen.
  4. Models trained under version 7 capture only without their sampling noise: `mean-scratch` s1 final deterministic 0.70, sampled 0.05 (25 shots and 22.6 grazes per episode); s2 0.73 against 0.13; `mean-ft-c` s0 final sampled 0.20 (measured deterministic 0.53). v2: 0.925 deterministic, 0.85-0.90 sampled. Action std (before tanh) with the beam within 5 mm: v2 0.057, `mean-scratch` 0.105-0.120; elsewhere v2 0.44, `mean-scratch` 0.22.
  5. After the collapse in fine-tuning the beam is far from the fly, not hovering next to it: `mean-ft` s0 at step 125,000 beam beyond 20 mm 69% of steps, 0.38 shots per episode; `mean-ft-c` s0 at 125,000 fly out of view 74% of steps.
  Reading (mine, not a gate): under version 7 a shot that the noise spoils startles the fly, so training episodes hold almost no captures (episode length 483-488) although the same policy captures 0.7 without noise; with no captures in the data nothing pushes the noise down near the fly (v6 training did, to 0.057), and the capture term is small against the critic's error. For fine-tuning this explains why captures do not come back, not the first departure (finding 5), which is still open.

Earlier, kept for the record: 2026-11-28 09:09 UTC (18:09 KST) — vast.ai instance **62995570** (Estonia, EPYC 7B13, 32 effective cores, about $0.14/h, bills until destroyed) runs `runs/_ops103/remote_run_mean.sh` from the bundle of commit 96b8477 (setup: 59 tests passed, torch 2.15.0+cpu, sb3 2.9.2, gymnasium 1.4.0, numpy 2.4.6, env 7; source sha256 equal the gate's). Nine runs of `gate-mean.md`; each measures itself when its training ends; markers and archives as in the gate-gamma run, except `runs/g103m/` and `/root/runs-g103m.tgz`. Helpers: `steps_mean.sh` (progress), `rsh.sh`, `poll.sh`. `fetch.sh` and `boot.sh` still name the gate-gamma conditions and paths (`runs-g103.tgz`, `runs/g103`, `g999-*`): adapt copies (`fetch_mean.sh`, `boot_mean.sh`) before use. First check at 09:11 UTC: all nine training, fine-tuning evaluations 3/3 at steps 0, 25,000, 50,000 (warm-up). The checkpoints that matter: 75,000 and 100,000 for `mean-ft` (updates begin at 50,000), 125,000 for `mean-ft-c`.
- 09:27 UTC, step 75,000: `mean-ft` evaluations 0/3, 1/3, 1/3 (captures lost again); `mean-ft-c` 3/3 each (still critic-only). Do not stop the runs for this: it is a declared outcome.
- Early value check (`runs/_ops103/ckpt.sh` copies checkpoints from the running instance into `runs/_early103m/`, `vc_early.sh` runs `value_check.py`, 30 episodes, outputs `runs/_diag103/value-mean/`): `mean-ft` s0 at 75,000: capture 0.100 (sampled), real G0 -11.91, critic q0 -5.14 — the critic now **over**estimates by about 7 (all-steps bias +11). `mean-ft-c` s0 at 75,000 (25,000 critic-only updates with the mean target): q0 -9.42 against G0 -8.72, calibrated, so the mean target does stop the downward drift online too. Reading (one run, early): with the min target the critic undervalues the capturing policy; with the mean target and a moving actor it overvalues what the actor moves to. Either way the actor follows a wrong critic. To check at `mean-ft-c` step 125,000 and on the other seeds.
- 09:41 UTC: `mean-ft-c` evaluations at 125,000: 0/3, 0/3, 1/3 (3/3 through 100,000); `mean-ft` at 100,000 and 125,000: 0-1/3. Value check: `mean-ft-c` s2 at 100,000 q0 -8.56 against G0 -9.12 (calibrated); at 125,000 capture 0.033, G0 -14.15, q0 -3.97; s0 at 125,000 capture 0.033, G0 -14.84, q0 -6.25. So a calibrated critic at the moment the actor starts does not help: within 25,000 steps of actor updates the critic overvalues by 9-10 and the captures are gone. Speed: about 25,000 steps per 7 minutes for fine-tuning (ends about 11:10 UTC), scratch about 50,000 per 15 minutes (ends about 14:30 UTC).

2026-11-28 — GATE `gate-mean.md` WRITTEN (option commit 13da1c2). Next: bundle from the gate commit, rent one vast.ai instance, train 9 runs (`mean-ft`, `mean-ft-c`, `mean-scratch` × seeds 0-2) with `runs/_ops103/remote_run_mean.sh`, read status and logs early.

2026-11-28 — NEXT EXPERIMENT ORDERED: after the report of the diagnosis the user said "고친 fine-tuning 시도해봐". The agent reads it, as before, as approval of what the run needs: committing the diagnosis it rests on, a `--critic-target mean` option in `scripts/train.py`, a new gate (`gate-mean.md`) written before training, and renting one vast.ai instance (about 10 hours, about $1). Verdict commits go through the review; push, PR and merge are not granted.

2026-11-28 — VALUE CHECK MEASURED AND COMMITTED: `diagnosis.md` in this issue's folder. The critic-only phase drove the critic about 5 too low for v2's own behaviour (the loaded critic had been calibrated); the actor then moved and the real discounted return fell. Why the critic drifts is open. Verdict commit: 109e011.

2026-11-27: issue registered by `issue-start` after the user said "머지까지 하고 다음 실험 진행해" (#101 merged as PR #102, 437efe2). Earlier the same day: "v2를 fine-tuning 하는 거로 학습 진행해봐". The agent's proposal of 500,000 steps and 3 seeds was shown twice and not objected to; it is used.

The agent reads "다음 실험 진행해" as approval of what the training needs: the seed commit, the `--init-from` commit, the gate commit and renting one vast.ai instance (about 5 hours, well under $1). Verdict and documentation commits go through the review gate again. Push, PR and merge are not granted for this branch.

2026-11-27 20:15 UTC (2026-11-28 05:15 KST) — MEASURED, INSTANCE DESTROYED, VERDICT COMMITTED (the user, 2026-11-28: "commit하고 학습 없이 재는 방법부터 진행해"). Next, ordered in the same message: measure without training why the updates degrade a capturing policy (the critic's predicted value against the realised return, for v2's own actions and for actions near them). Both gates of `gate-gamma.md` are **reject**; aimer v2 stays (details in its `## Verdict`):
- `g999-scratch` and `g999-ft`: capture 0.000, 10.000 s in every model (v2: 0.843, 4.851 s). `g99-ft` (control): 0.395, 7.754 s.
- Declared reading: loses / loses -> open. The discount hypothesis is not supported (0.999 learned less than 0.99, not even tracking in two from-scratch runs), and the critic-only phase did not prevent the fall (evaluations 3/3 through step 100,000, down at 125,000 in all six fine-tuning runs).
- Measured and new: fine-tuning lowered the training return itself (v2 with sampled actions -13 to -20 per episode; after the updates -33 to -45), so the updates lose a better-paying policy rather than find another. #101's reading "captures were never met" does not hold: these runs met captures and left them.
- Committed after the user's approval: the verdict in `gate-gamma.md`, `gate/` (3 pooled and 9 per-model CSVs), correction notes in #101's `diagnosis.md` and `hard-env-from-scratch.md`, this doc. Push, PR and merge are not granted.
- Checked on 2026-11-28 from the TensorBoard logs (`runs/_ops103/curves2.sh`): in `g99-ft` the entropy coefficient did not rise (0.007 -> 0.003-0.006 over training) and critic loss stayed 0.1-0.8, so a growth of exploration noise is not indicated (indirect; the action standard deviation is not measured). In `g999-ft` the entropy coefficient rose to 0.02-0.05 and critic loss to 3-17; in `g999-scratch` s0 and s2 critic loss rose to 2-5.
- Fetched and verified (sha256, 9 `model.zip`, 36 outputs, gate hashes): models in `runs/g103/`, archives and outputs in `runs/_download103/` (`measure/out/`, `sl/` logs and state, `pilot/` for attempt 1 and the pilot); gitignored — do not remove this worktree. Instance 62869761 destroyed at about 20:12 UTC (`vastai show instances`: none); about 5.6 h at about $0.11/h.
- Not done, after the review: README, viewer data (history, lineage, a row for `algo.initFrom` and `algo.gamma`), published runs, `published/issues/103.json`, pointer removal, PR.
- Next step is the user's decision. The agent's view: stop trying to train the aim under version 7 with this reward by more of the same; either keep v2 and return to the fire decision on top of v2 (fire-only on a fixed aim), or first measure why policy improvement degrades a capturing policy (for example the critic's error near the fly) before another training run.

The paragraph below describes the launch of this run.

Launched 2026-11-27 14:41 UTC (23:41 KST): vast.ai instance **62869761** (Nebraska, 48 cores, about $0.11/h, bills until destroyed) runs `runs/_ops103/remote_run.sh` from the bundle of commit 26f16c1 (setup: 59 tests passed, torch 2.15.0+cpu, sb3 2.9.2, gymnasium 1.4.0, numpy 2.4.6, env 7). It trains the 9 runs of `gate-gamma.md`; each run measures itself when its training ends (rule fly 200 episodes, beam reaction off 200, neural fly 60 stimulus off and on); at the end it writes `gate/<cond>.csv`, per-model files and packs `/root/runs-g103.tgz`, `/root/measure.tgz`, `/root/state-logs.tgz`, `/root/manifest.sha256`. Markers in `/root/ft/state/`: `TRAINING_STARTED`, `<cond>-s<k>.TRAINED`, `.DONE` or `.FAILED` per run, `PARTIAL` if any run failed, `RESULTS_READY`. Expected: fine-tuning runs about 5 hours, from-scratch runs about 9-10 hours. The user went to sleep ("난 잔다?"); the agent watches to the end, fetches, computes the bootstraps and writes the verdict uncommitted. Helpers (`runs/_ops103/`, gitignored): `steps.sh` (evaluation captures by step for every run), `poll.sh [pattern]`, `early.sh`, `rsh.sh`. `fetch.sh` (verifies sha256, 9 models, 36 outputs, gate hashes; copies the gate CSVs into `gate/`; destroys the instance) and `boot.sh` (all bootstraps of `gate-gamma.md`) are adapted for this gate and untested. Order when `RESULTS_READY`: `fetch.sh`, `boot.sh`, then the training curves with #101's `diagnosis/curves.py` for the declared reading. Do not stop these runs early because a condition loses captures: that is one of the outcomes the gate declares; stop only for a crash.

2026-11-27, after the report: the user ordered the recommended next experiment ("권장안대로 다음 실험 진행해"): train with discount 0.999, from scratch and as fine-tuning of v2, under a new gate. The agent reads this as approval of what that needs (the option commit, the new gate commit, renting one instance for about 9 hours, about $1), as before; verdict commits go through the review. Plan: (1) `scripts/train.py`: `--gamma` and `--init-critic-steps K` (after the warm-up, K steps in which only the critic is updated, so the loaded actor is not moved by a critic that still holds the values of another environment or discount), with `--init-warmup`; (2) `gate-gamma.md` before training; the old `gate.md` gets a closing note (candidate stopped, no verdict); (3) 9 runs on vast.ai: `g999-scratch` (1,000,000 steps), `g999-ft` and the control `g99-ft` (500,000 steps, warm-up 50,000, critic-only 50,000); (4) measure, verdict for review. The control separates the two readings of the pilot: a critic that did not fit the new environment (then `g99-ft` keeps capturing) or the discount (then only `g999-ft` does). The presentation document and #101's diagnosis are corrected after this result, in this branch.

2026-11-27 14:00 UTC — PILOT DONE, NO GATE RUN EXISTS, DECISION NEEDED FROM THE USER. `--init-warmup N` is implemented (uncommitted in `scripts/train.py`; a subclass overrides `_sample_action` so the loaded policy acts during `learning_starts`; the first version, an instance attribute, broke `model.save` with a pickle error). Pilot on the instance (protocol check on training behaviour, not on the gate's seeds): warm-up 10,000 and 50,000 steps, three source models each, 90,000 steps. Result: during the warm-up the evaluations stay 3/3 and training episodes are captures (episode length about 260-320, as v2 with sampled actions); once updates start the evaluation falls to 0/3-1/3 within 10,000-20,000 steps in all six runs (w10000: 3/3 at 10k, 0-1/3 at 20k, 0/3 at 30k; w50000: 3/3 through 50k, 0-1/3 at 60k). The entropy coefficient stays near 0.005 and critic loss is ordinary, so it is not a noise blow-up and not the empty buffer alone. Reading (the agent's hypothesis, NOT measured): with the discount 0.99 (a horizon of about 2 s) and a capture reward of 10, triggering the rule's shot is a bad bet under version 7 — about 12% of shots capture, the rest startle the fly and cost the "lost" or beam-distance penalty for about a second — so policy improvement moves the beam to just outside the trigger radius. That would also explain `v7-rule` (more time in view, half as many shots per visible second, trigger at the edge of the radius) and the fire conditions that stop firing. Against it stands only the undiscounted return: v2 under version 7 earns about -12 per episode, the hovering policies about -24 to -29 (`runs/_ops103/returns.sh`), so capture is better over a whole episode but not within a 2 s horizon. This changes #101's diagnosis from "captures were never met" to possibly "captures do not pay under this discount and reward"; the buffer-prefilled runs met captures and still left them. Candidates for the next step, the user's decision: (a) train with a longer horizon (discount 0.999 covers the 10 s episode) and/or a larger capture reward, from scratch and as fine-tuning, with its own gate; (b) lower the cost of a miss in training only (curriculum on `evade_laser`); (c) stop here and document. Pilot and attempt-1 outputs (TensorBoard logs, evaluation episodes, logs; no checkpoints): `runs/_download103/pilot/` (gitignored), sha256 verified. Instance 62861119 DESTROYED at about 14:05 UTC (`vastai show instances`: none); it ran about 40 minutes, a few cents. Uncommitted in this worktree: `--init-warmup` in `scripts/train.py` and this document. Commits so far: 3a08147 (seed), 722ebf8 (`--init-from`), 4c894a1 (gate). The gate's candidate as written (plain `--init-from`, 500,000 steps) was started and stopped; the gate has no verdict and needs an amendment or a replacement before any further run.

ATTEMPT 1 STOPPED by the agent at 2026-11-27 13:45 UTC, about 28,000 steps in: the warm start was lost at once. Training episode length was 470-500 of 500 from the first 2,000 steps on in all three runs (the loaded v2 with sampled actions captures 74% under version 7), and the 25,000-step evaluations captured 0/3 each (step 0: 3/3). Reading: SAC began updating after 100 random-action steps on a nearly empty buffer, the critic was refitted to that data and the actor followed. No gate seed was measured. Its logs, state and runs are kept on the instance in `/root/attempt1/` (fetch them with the rest). The instance (62861119) is kept and reused. Fix under way: `--init-warmup N` (the loaded policy acts for N steps without any update, filling the buffer), a local smoke run, an amendment to the gate written before the new runs are trained, then attempt 2. The paragraph below describes attempt 1's launch.

Attempt 1 ran from 2026-11-27 13:30 UTC (22:30 KST): vast.ai instance **62861119** (Norway, 32 cores, about $0.09/h, bills until destroyed) runs `remote_run.sh` from the bundle of commit 4c894a1: setup (59 tests passed, torch 2.15.0+cpu, sb3 2.9.2, gymnasium 1.4.0, numpy 2.4.6, env 7; the three source models' sha256 equal the gate's), then the 3 fine-tuning runs, then by itself the measurements (rule fly 200 episodes, beam reaction off 200, neural fly 60 stimulus off and on), then packing. Step-0 evaluations are the loaded v2 models (3/3 captures each). Markers in `/root/ft/state/`: `TRAINING_STARTED`, `TRAINING_ENDED`, `RULE_READY` (gate files in `/root/ft/gate/`), `RESULTS_READY` or `FAILED`. Archives when done: `/root/runs-g103.tgz`, `/root/measure.tgz`, `/root/state-logs.tgz`, `/root/manifest.sha256`. Local helpers in `runs/_ops103/` (gitignored): `steps.sh` (progress), `poll.sh [pattern]` (foreground, about 9 minutes), `rsh.sh '<cmd>'`, `ssh_target.txt`, `instance_id.txt`. Written, untested: `fetch.sh` (downloads and verifies the three archives, checks 3 `model.zip` and 12 outputs, copies the gate CSVs into `gate/`, then destroys the instance) and `boot.sh` (all bootstraps of the gate). Order when `RESULTS_READY`: `fetch.sh`, `boot.sh`, training curves with #101's `diagnosis/curves.py`. After that: verdict into `gate.md` (uncommitted, for the user's review).

Where things are:
- v2 models: `C:\Users\neighbor\Documents\Code\Github\FlyTracker-88\runs\g88\accel-pen-rule-s{0,1,2}\2026-11-25_*` (gitignored; do not remove that worktree).
- #101's models, measurement outputs and vast.ai helper scripts: `C:\Users\neighbor\Documents\Code\Github\FlyTracker-101\runs\` (`g101/`, `_download101/`, `_diag101/`, `_ops101/`), gitignored; do not remove that worktree. Helper scripts for this issue are adapted from `_ops101/` into this worktree's `runs/_ops103/`.
- v2's gate file (baseline): `docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds/gate/accel-pen-rule.csv`, sha256 1a7fbb9333bc644dcba973219a478cef387e0b8d242f707a42fbb4ae526ea567.
- Traps: sessions bound to another worktree work here by absolute path and script files; the harness kills idle background shells when memory is low, so poll in the foreground; vast.ai needs the onstart command that fixes owner and modes of `/root/.ssh` (see #101's doc).

## Work Log
<!-- one `### <commit title>` per commit, written BEFORE the commit and staged with it -->

### chore: 조준기 v2를 환경 버전 7에서 fine-tuning하기 (#103)
> why: issue registered, branch and worktree created, this document seeded
#### Scope
This document, the registry row in `docs/issues/README.md`, the pointer line in `AGENTS.md`.
#### Changes
- Summary, goal, scope, out of scope and done criteria written from #101's diagnosis and the user's order.
#### Verification
- `issue-start` summary: issue #103 (Feature, labels enhancement and training, Priority High, assigned), branch from `origin/main` @ 437efe2 (the squash merge of #101).
#### Notes
- No code in this commit.

### feat: 학습을 기존 모델에서 이어 가는 옵션 넣기 (#103)
> why: Scope 1 — fine-tuning needs `train.py` to start from an existing model
#### Scope
`scripts/train.py`, `README.md`, this doc.
#### Changes
- `--init-from <run folder or .zip>`: `ALGO.load(model, env=new env)` then `set_random_seed(--seed)`; `learn()` counts steps from 0 with an empty replay buffer. `algo.initFrom = {run, modelSha256}` in `config.json` (run name only, no path).
- README: one paragraph and an example under the training options.
#### Verification
- Smoke (`runs/_ops103/smoke.sh`, 3,000 steps from v2 s0 under version 7, not a result): step-0 evaluation captures 3/3 (the loaded v2), training runs to the end, `config.json` has `envVersion` 7 and `initFrom` with the model's sha256 (9836be4f…), no local path in it. A model with another action shape (policy fire from a rule-fire model) stops with SB3's `ValueError: Observation spaces do not match`.
- `pytest -q`: 288 passed (287 in the full run plus `tests/test_viewer_attitude.py` rerun after `npm ci`; it had failed only because the fresh worktree had no `viewer/node_modules`). No test trains from a model; the smoke run is the check.
#### Notes
- SAC's first `learning_starts` (100) steps use random actions as in any run, and the first updates sample a nearly empty buffer. In the smoke run the 3-episode evaluation went from 3/3 to 2/3 after 1,500 steps; whether fine-tuning dips early is to be read from the real runs' curves, not from this.
- No viewer row for `algo.initFrom` yet (follow-up candidate, with the results).

### docs: fine-tuning한 조준기를 v2와 견줄 판정 기준을 학습 전에 적기 (#103)
> why: the comparison rules have to exist before anything of this issue is trained or measured
#### Scope
`docs/issues/feature/103-feature-aimer-v2-finetune-env7/gate.md`, this doc.
#### Changes
- Gate: `v7-ft` (three v2 models trained 500,000 more steps under version 7) against aimer v2 on `time`, P >= 0.90, capture and per-model exclusions as in #101's Gate A. Baseline and truth files are the frozen ones of #91 and #101 (sha256 in the gate). Source models listed with sha256.
- The reading for #101's diagnosis is declared before training (what the training curves should show, and what each outcome would mean).
#### Verification
- sha256 of the three v2 `model.zip` files taken from `FlyTracker-88/runs/g88/`; s0's equals the value the smoke run recorded in `algo.initFrom`.
#### Notes
- Threshold and exclusions were approved by the user for #101's Gate A; candidate, length and seeds are the agent's proposal, ordered by the user on 2026-11-27.

### feat: 이어 학습할 때 buffer를 먼저 채우고 critic부터 맞추는 옵션과 할인율 옵션 넣기 (#103)
> why: plain `--init-from` lost the loaded policy within 2,000 steps (attempt 1), and a buffer warm-up alone lost it once updates began (pilot); the next experiment changes the discount
#### Scope
`scripts/train.py`, `README.md`, this doc.
#### Changes
- `--init-warmup N`: a subclass of the algorithm overrides `_sample_action`, so the loaded policy acts during `learning_starts = N`; no update happens in that time.
- `--init-critic-steps K` (SAC): for K steps after the warm-up, `train()` swaps the actor's and the entropy coefficient's optimizers for one that does not step, only for the duration of the call, so saved models always hold the real optimizers.
- `--gamma`: passed to a new model or set on a loaded one. `config.json`: `algo.gamma`, `algo.initFrom.warmupSteps`, `criticOnlySteps`.
- README: what the three options do and why.
#### Verification
- Smoke (`runs/_ops103/smoke3.sh`, not a result): from v2 s0 with warm-up 600, critic-only 800, discount 0.999. Hashes of the parameters at the checkpoints: actor and critic equal the source at steps 0 and 400; at 800 and 1200 the critic differs and the actor and `log_ent_coef` are unchanged; from 1600 on all three change. Checkpoints load with plain `SAC.load`, optimizer class Adam, `gamma` 0.999. A from-scratch run with `--gamma 0.999` records and uses it.
- Evidence for the need: attempt 1 and the pilot, in Current State.
- `pytest -q`: 288 passed.
#### Notes
- The first version of the warm-up set a function on the model instance and failed at `model.save` (cannot pickle); the subclass replaced it.
- No test trains from a model; the smoke script is the check.

### docs: 할인율 0.999로 학습한 조준기를 견줄 판정 기준을 학습 전에 적기 (#103)
> why: the first gate's candidate was stopped unmeasured; the next experiment needs its rules before training
#### Scope
`gate-gamma.md` (new), `gate.md` (closing note under Verdict), this doc.
#### Changes
- `gate-gamma.md`: `g999-scratch` (gate S) and `g999-ft` (gate F) against aimer v2 on `time`; `g99-ft` as the control; fine-tuning protocol (warm-up 50,000, critic-only 50,000) fixed without tuning; the reading of the four outcomes of the two fine-tuning conditions declared before training; selection rule if both gates pass.
- `gate.md`: no verdict; what happened to its candidate and to the pilot; pointer to the replacement.
#### Verification
- Baseline and truth sha256 copied from #101's gate; source model sha256 from the first gate.
#### Notes
- What was known about the candidates when the gate was written is stated in it: the pilot (discount 0.99, no critic-only phase) and a 2,400-step smoke run.

### docs: 할인율 0.999 학습과 fine-tuning의 측정값과 판정 적기 (#103)
> why: the nine runs of `gate-gamma.md` are measured; committed after the user's review ("commit하고 …", 2026-11-28)
#### Scope
`gate-gamma.md` (`## Verdict`), `gate/*.csv`, `gate/models/*.csv`, correction notes in `docs/issues/feature/101-feature-sac-aim-fire-env7/diagnosis.md` and `hard-env-from-scratch.md`, this doc.
#### Changes
- Verdict: gates S and F reject; control reported; training curves; the declared reading (loses / loses, open); what the result does and does not show.
- #101's two documents: a dated note that the reading "no captures during training, so no precision" is contradicted by this issue's runs.
#### Verification
- `boot.sh`: every gated P(better) 0.000; `fetch.sh`: sha256 of three archives OK, 9 models, 36 outputs, the 12 gate CSVs equal the hashes taken on the instance; instance destroyed.
- Training curves from the fetched TensorBoard logs with #101's `diagnosis/curves.py`.
#### Notes
- Attempt 1 (plain `--init-from`) was the agent's design error: the risk of updating on an empty buffer was noted in the work log and the run was started anyway. It cost about 15 minutes; the user had asked for logs to be read before waiting, which is how it was caught.

### docs: critic이 본 가치와 실제 보상을 견줘 fine-tuning이 포획을 잃은 원인 재기 (#103)
> why: the user ordered the measurement without training ("commit하고 학습 없이 재는 방법부터 진행해", 2026-11-28). Committed when the user ordered the experiment that rests on it ("고친 fine-tuning 시도해봐").
#### Scope
`docs/issues/feature/103-feature-aimer-v2-finetune-env7/diagnosis.md`, `diagnosis/value_check.py`, `diagnosis/value_pairs.py`, `diagnosis/critic_refit.py`, this doc.
#### Changes
- `value_check.py`: rolls a checkpoint out in its training environment with sampled actions and compares the critic's value with the realised discounted return; `value_pairs.py`: paired bootstrap of the start return between two checkpoints.
- `diagnosis.md`: the loaded critic was calibrated under version 7 (q0 - G0 within 0.6); critic-only training moved it about 5 too low for v2's own behaviour; the real discounted return fell 2.0 to 4.6 once the actor was updated (P(higher) 0.000 in each run); by step 500,000 the discounted return is within 0.5 to 1.3 of v2 while the captures are not back.
#### Verification
- `runs/_ops103/vc.sh g99-ft-s{0,1,2} 30 50000 75000 100000 125000` and `... 500000`; outputs in `runs/_diag103/value/` (gitignored). Rollouts at 50,000, 75,000 and 100,000 are identical (same capture and return), which confirms the actor was frozen there.
- Follow-up ordered by the user ("진행해봐"): `diagnosis/critic_refit.py` (`runs/_ops103/refit.sh collect|fit`), 50,000 transitions of each v2 model, 30,000 critic updates. Min target: q0 falls 2.5 to 3.4 in all three; mean target: within 0.7 of the real return; own target (s0 only): -9.62 against -9.52. Buffers and outputs in `runs/_diag103/refit/` (gitignored).
#### Notes
- The drift is caused by the clipped double-Q target (measured). Where the two critics disagree is not measured, and no training run with a mean target exists.
- The Korean presentation document (`hard-env-from-scratch.md`) still says the cause is unknown; update it with this result after the review.

### feat: SAC가 다음 상태의 값을 두 critic의 평균으로 잡는 옵션 넣기 (#103)
> why: `diagnosis.md` — the min of two target critics drives the value of a capturing policy down under version 7; the next experiment trains with the mean
#### Scope
`scripts/train.py`, `README.md`, this doc.
#### Changes
- `--critic-target min|mean` (SAC only, default `min`). With `mean`, a subclass swaps `critic_target` during `train()` for a module that returns the mean of the two target critics twice, so SB3's `min` over them is the mean; the real target network is put back after each call (polyak updates act on its parameters, saved models hold the plain network). Works from scratch and with `--init-from`. `config.json`: `algo.criticTarget` when not `min`.
- README: one paragraph.
#### Verification
- Smoke (`runs/_ops103/smoke4.sh`, not a result): fine-tuning from v2 s0 with warm-up 600 and `mean`: actor, critic and target equal the source through step 400 and change from 800 on (target network is updated); checkpoints load with plain `SAC`, `critic_target` is `ContinuousCritic`; from scratch, `mean` and `min` with the same seed give different critics; `criticTarget` recorded.
- `pytest -q`: 288 passed.
#### Notes
- The actor's loss still uses the smaller of the two critics at the sampled action (SB3 as it is); only the bootstrap target changes, which is what `critic_refit.py` measured.

### docs: critic 값을 평균으로 잡은 학습을 v2와 견줄 판정 기준을 학습 전에 적기 (#103)
> why: the corrected fine-tuning needs its rules before training
#### Scope
`gate-mean.md` (new), this doc.
#### Changes
- `mean-ft` (gate M: v2 continued under version 7, warm-up 50,000, no critic-only phase, mean target), `mean-scratch` (gate S: from scratch, mean target), `mean-ft-c` (reported: as `mean-ft` plus 50,000 critic-only steps). Baseline, metric, threshold and exclusions as in `gate-gamma.md`. The reading for the diagnosis is declared before training.
#### Verification
- Baseline, truth and source-model sha256 copied from `gate-gamma.md`.
#### Notes
- `mean-scratch` was added by the agent: it costs nothing extra on the same instance and tests whether the same pessimism explains #101's `v7-rule`. It doubles the wall time (about 10 hours instead of 5); the fine-tuning results can be read at about 5 hours.

### docs: critic 값을 평균으로 잡은 학습의 판정과 그 뒤의 행동 분석 적기 (#103)
> why: gate-mean was measured; the user asked what the problem is and then to merge both ("직전 실험과 분석 결과도 머지해놔")
#### Scope
`gate-mean.md` (Verdict), `gate-mean/` (gate CSVs), `diagnosis.md` (Follow-up 2), `diagnosis/behaviour.py` (new), this doc.
#### Changes
- Verdict: Gate M (`mean-ft` 0.218 / 8.831 s) and Gate S (`mean-scratch` 0.578 / 6.635 s) reject against v2 (0.843 / 4.851 s), P 0.000; all declared readings fail. Aimer v2 stays.
- `behaviour.py`: time by beam-distance band, shots, grazes, action std near the fly, return by reward term, reward around a graze, and `--no-fire` (same aim, fire rule off).
- `diagnosis.md`: the min target is withdrawn as the explanation; four measured points (noise removes captures of version-7 models, capture is +1.6 of G0, a graze costs nothing in shaping, after the collapse the beam is far away).
#### Verification
- Instance run: 9 models, 36 measurement outputs, archive sha256 and gate hashes matched (`runs/_ops103/fetch_mean.sh`); instance 62995570 destroyed, `vastai show instances` empty.
- Bootstraps `runs/_ops103/boot_mean.sh`, post hoc `boot_mean_posthoc.sh`; curves `curves_mean.sh`; behaviour `beh.sh` (outputs `runs/_diag103/behaviour/`).
#### Notes
- The behaviour numbers are single runs of 20-40 episodes, not gated. The first departure in fine-tuning is unexplained.
- `mean-scratch` against `v7-rule` (P 1.000 on time) was not declared and resamples episodes, not training seeds.

### feat: SAC의 entropy 목표를 정하는 옵션 넣기 (#103)
> why: `diagnosis.md` Follow-up 2 point 1 — the next experiment trains with less action noise
#### Scope
`scripts/train.py`, `README.md`, this doc.
#### Changes
- `--target-entropy <float>` (SAC only). From scratch it is passed to SAC; with `--init-from` it replaces the loaded model's target. `config.json`: `algo.targetEntropy` when given.
- README: one paragraph.
#### Verification
- Smoke (`runs/_ops103/smoke5.sh`, not a result): fine-tuning from v2 s0 with `--target-entropy -4 --reward action_change=1.0 capture=50`, warm-up and critic-only phase: saved model has `target_entropy` -4.0 and the entropy coefficient fell from 0.00748 to 0.00517 once the actor was updated; from scratch with -4 the saved target is -4.0, without the option -2.0; `targetEntropy` and `capture` 50 recorded in `config.json`.
- `pytest -q`: 288 passed.

### docs: noise를 줄이거나 포획 보상을 키운 학습을 v2와 견줄 판정 기준을 학습 전에 적기 (#103)
> why: the overnight run ordered by the user needs its rules before training
#### Scope
`gate-noise.md` (new), this doc.
#### Changes
- Six candidates, each a gate against v2 on `time`: `ent-`, `cap-`, `entcap-` × `scratch` (1M steps), `ft` (500k from v2, warm-up 50k, critic-only 50k); entropy target -4, capture reward 50, mean critic target. Controls are `mean-scratch` and `mean-ft-c` of `gate-mean.md`. Readings for the diagnosis declared (last-fifth training episode length below 400 in two of three runs).
#### Verification
- Baseline, truth and source-model sha256 copied from `gate-gamma.md`.
#### Notes
- Entropy target and capture reward are one value each, from arithmetic in the gate doc, not tuned. Six looks: a pass below P 0.99 is flagged for a repeat before naming aimer v3.

### docs: noise와 포획 보상 학습의 판정과, 이어 학습이 처음 1,000 step에 무너지는 지점 분석 적기 (#103)
> why: the user ordered the conclusion, its evidence and the experiments documented and committed before the next run
#### Scope
`gate-noise.md` (Verdict), `gate-noise/` (6 pooled + 18 per-model CSVs), `diagnosis.md` (Follow-up 3, note in Answer, Reproduce), `diagnosis/departure.py`, `diagnosis/hybrid.py` (new), this doc.
#### Changes
- `gate-noise.md`: all six gates reject (P 0.000 on time and capture), every candidate worse than its control, no declared reading supported; per-model values, training curves, sampled against deterministic capture of eight final models.
- `diagnosis.md` Follow-up 3: dense-checkpoint run (every 1,000 steps); captures gone at 101,000; action change by band; hybrid policies show the near-fly change alone removes the captures; the critic's promised gain 0.04-0.07; reading and its limits.
- `departure.py`: per checkpoint, action change and std by band against a reference checkpoint, critic's value of the reference action against the real return, promised gain, own rollout. `hybrid.py`: rollouts mixing two actors by band.
#### Verification
- `fetch_noise.sh`: 18 models, 72 outputs, all sha256 equal; instance 63039799 destroyed, `inst.sh` listed none.
- `boot_noise.sh` (10,000 resamples, seed 42, N = 200); baseline and truth sha256 printed equal to the gate's.
- `departure.py` ran on `mean-ft-c-s0` (25,000-step checkpoints) and on the dense run; `hybrid.py` on the dense run at 101,000.
#### Notes
- Follow-up 3 is one run, one seed, 10-20 episodes per number. The mechanism is the agent's reading, not tested.
- Neural-fly and no-evade outputs of gate-noise are in `runs/_download103n/measure`, not tabulated.

### feat: SAC에서 actor의 learning rate만 따로 정하는 옵션 넣기 (#103)
> why: Follow-up 3 reads the loss of captures as the actor moving faster than the critic can judge; the test needs a slower actor
#### Scope
`scripts/train.py`, `README.md`, this doc.
#### Changes
- `--actor-lr <float>` (sac only): a subclass resets the actor optimizer's learning rate after SB3's per-train update of all optimizers. Recorded as `algo.actorLr` only when given; default behaviour unchanged.
- README: one paragraph.
#### Verification
- `runs/_ops103/smoke6.sh`: fine-tuning and from-scratch runs with `--actor-lr 1e-5` save actor lr 1e-5 and critic lr 3e-4; a run without it saves 3e-4 for both; `--algo td3 --actor-lr` is refused; `config.json` has `actorLr` only in the two runs that gave it.
- `pytest -q`: 288 passed.

### docs: actor의 learning rate를 낮춘 이어 학습을 v2와 견줄 판정 기준을 학습 전에 적기 (#103)
> why: the run on the rented instance needs its rules before training
#### Scope
`gate-lr.md` (new), this doc.
#### Changes
- Three candidates (`lr10-ft` 3e-5, `lr30-ft` 1e-5, `lr300-ft` 1e-6), each a gate against v2 on `time`; control `mean-ft-c`. Readings declared: survives the first actor updates (2 of 3 captures at step 125,000 in two of three runs), keeps capturing, and that `lr300-ft` alone is not support because an unmoved actor captures by construction.
#### Verification
- Baseline, truth and source-model sha256 copied from `gate-gamma.md`.

### docs: actor의 learning rate를 낮춘 이어 학습의 판정 적기 (#103)
> why: the nine runs of `gate-lr.md` were measured
#### Scope
`gate-lr.md` Verdict, `gate-lr/` (3 pooled + 9 per-model CSVs), this doc.
#### Changes
- All three reject (P 0.000 on time and capture). Declared readings leave the hypothesis undecided. Post hoc notes on the early loss, seed spread, and how far the actors moved.
#### Verification
- 9 models, 36 outputs, sha256 checked after download; `boot_lr.sh` output pasted from the 10,000-resample runs; `evals_lr.sh`, `curves_lr.sh`, `dep_lr.sh` for the readings.

### feat: 규칙 초파리의 빔 반응을 끄는 환경 옵션 넣기 (#103)
> why: the procedure control needs to continue v2's training in its own environment (version 6 = version 7 without the beam reaction)
#### Scope
`scripts/_common.py`, `README.md`, this doc.
#### Changes
- `--no-beam-reaction` in the shared environment options: sets `FlyParams.evade_laser = False` for training and evaluation environments; recorded in `config.json` under `env.fly.evade_laser`. Default behaviour unchanged.
#### Verification
- `runs/_ops103/smoke7.sh`: a fine-tuning run with the option records `evade_laser: false`, one without records `true`; `measure_v7.py --no-beam-reaction` on v2 seed 0 gives the same per-seed file as `measure_noevade.py`; `pytest -q`: 288 passed.

### docs: fine-tuning 절차 자체가 문제인지 가릴 대조 실험의 기준을 학습 전에 적기 (#103)
> why: the user asked whether the rejects come from a wrong setup; the procedure was never run in v2's own environment
#### Scope
`gate-control.md` (new), this doc.
#### Changes
- Control `v6-ft-mean` / `v6-ft-min` (the procedure with the beam reaction off; reading on capture: keeps >= 0.93, breaks <= 0.80) and gate `crit-ft` (version 7, critic-only phase 250,000 steps, 700,000 steps in all). Consequences fixed before training, including withdrawing "fine-tuning under version 7 does not work" if the control breaks.
#### Verification
- Baseline and truth sha256 copied from `gate-lr.md`; the beam-reaction-off baseline is produced in the run and must reproduce 0.982 / 2.611.

### docs: 처방 실험을 사용자 지시로 멈춘 것 적기 (#103)
> why: the user moved the work to #108 and ordered the remaining runs stopped; the gate must say it was not measured
#### Scope
- `gate-remedy.md` (Verdict), this document (Current State).
#### Changes
- Verdict: not measured, stopped at 22:06 UTC, no candidate adopted or rejected.
#### Verification
- On the instance after the kill: 0 processes of `/root/ft/.venv/bin/python`, 0 of `remote_run_rem.sh`, 9 training processes of `/root/ft108` still alive.
#### Notes
- First kill attempt used `pkill -f`, which also matched the ssh session and left the 24 training processes alive; they were then killed by pid.

### merge: 보류 중인 #103 branch에 main 합치기 (#103)
> why: the user ordered the merge of the branches that are not in progress
#### Scope
- Merge commit of origin/main (PR #109, PR #110) and this document.
#### Changes
- None in code beyond what main brought.
#### Verification
- Automatic merge, no conflict. Whole test suite on the merged tree: 288 passed.
#### Notes
- `gate-remedy.md` has no measurement; its options (`--critic-net`, `--actor-net`, `--n-critics`, `--bc-weight`, `--cql-weight`) are tested only by their smoke runs and unit tests.
- Not reviewed by a second reader.

## Management Notes
### Follow-up Candidates
- Fire learning on the best aimer after this gate (fire-only on a fixed aim, or one network continued from the aim with a rule-like fire start).
- A viewer row for `algo.initFrom` on the aimer card.
### References
- `docs/issues/feature/101-feature-sac-aim-fire-env7/diagnosis.md`, `hard-env-from-scratch.md`, `gate.md`.
