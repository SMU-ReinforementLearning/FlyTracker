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
2026-11-27: issue registered by `issue-start` after the user said "머지까지 하고 다음 실험 진행해" (#101 merged as PR #102, 437efe2). Earlier the same day: "v2를 fine-tuning 하는 거로 학습 진행해봐". The agent's proposal of 500,000 steps and 3 seeds was shown twice and not objected to; it is used.

The agent reads "다음 실험 진행해" as approval of what the training needs: the seed commit, the `--init-from` commit, the gate commit and renting one vast.ai instance (about 5 hours, well under $1). Verdict and documentation commits go through the review gate again. Push, PR and merge are not granted for this branch.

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

## Management Notes
### Follow-up Candidates
- Fire learning on the best aimer after this gate (fire-only on a fixed aim, or one network continued from the aim with a rule-like fire start).
- A viewer row for `algo.initFrom` on the aimer card.
### References
- `docs/issues/feature/101-feature-sac-aim-fire-env7/diagnosis.md`, `hard-env-from-scratch.md`, `gate.md`.
