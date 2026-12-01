# 79 viewer에 seed 200개 측정 결과를 올리고 재생할 에피소드를 기준으로 고르기

## Document Relations
- Issue: #79
- Branch: `79-feature-viewer-measured-results-picked-episodes`
- Umbrella: (none)
- Status: done

## Summary
A published run can now carry the results measured over many seeds (numbers only) and a few episodes picked from them by a fixed rule, and the viewer reads its capture rate from the measured results. Before, the viewer showed the first three seeds of each run and computed the capture rate from those three, so the rate could only be 0, 33, 67 or 100 % while the numbers the team compares (200 seeds) lived in CSV files the viewer never read.

## Goal
- The capture rate, capture time and misfires a reader sees in the viewer are the measured ones wherever a measurement exists.
- The episodes a reader replays are chosen by a stated rule (fastest, middle, slowest, a miss, most misfires), not by seed order, and each says why it was picked.
- Adding this to a run is one command, and it refuses to write when the re-recorded episode differs from the measured row.

## Scope
- `flytracker/record.py`: `pick_seeds()`, `write_measured()`, `add_picked_episodes()`, constants `MEASURED_FORMAT`, `PICK_TAG`, `PICKS`.
- `scripts/publish_measured.py` (new): CSV → `published/<run>/measured.json`; with `--aimer`, re-records the picked seeds into `episodes/picked/` after checking each against its CSV row.
- `scripts/record_match.py`: `describe()` extracted so both scripts build the same episode meta.
- `viewer/vite.config.js`: `measuredOf()` attaches a `measured` summary to each run of the index; `checkpointsOf()` skips the `picked` tag.
- Viewer: sidebar rate from `runRate()`; run panel shows a "에피소드 N개 측정" block instead of the checkpoint stats when a measurement exists; the "고른 에피소드" group lists the pick reason in place of the episode number.
- Data: the twelve #72 runs get `measured.json` from `docs/issues/feature/72-…/data/`; the four rule-fly runs also get picked episodes.
- `tests/test_measured.py` (new), README (실행 올리기, 실행 목록, 실행 패널), `ui-text.glossary.md`, `published/issues/72.json` (one note).

## Out Of Scope
- Picked episodes for the neural-fly runs: about 0.9 MB per episode, 36 MB for eight runs. They get the measured numbers only.
- Measurements of other issues (#69, #51, #35): #69's CSV has the columns but its runs were not touched here; #51 and #35 have gate CSVs without shots and misfires.
- Thinning checkpoints of training runs at publish time (proposed to the user as a separate step).
- The issue page: it shows no capture rate of its own, so nothing changes there.
- Removing the three seed-order episodes of each run: they stay; left/right arrows across checkpoints rely on them.

## Done Criteria
- [x] `measured.json` on the twelve #72 runs; its summary reproduces the README table (v0 198/200, 4.894 s, 0.50; v1 584/600, 3.026 s, 0.60; neural rows).
- [x] Picked episodes on the four rule-fly runs, each equal to its measured row (test).
- [x] Sidebar and run panel read the measured rate; the picked group shows reasons and no capture count.
- [x] `pytest` and `npm run build` pass.
- [x] User approved the screen and the pick rule. (2026-12-01: the user ordered the merge of the open branches and chose this one; the screen and the pick rule were not discussed separately)

## Current State
2026-12-01. DONE. Committed as 456798c, origin/main merged in (six conflicts), pointer removed, PR opened and merged on the user's order. The paragraph below is the state before the commit. The note about the #72 worktree still holds: the three SAC models needed to re-record picks are only there.

Implemented and captured, nothing committed. Waiting for the user's review (Pre-Commit Review Gate). Preview: `npm run build --prefix viewer`, then `npx vite preview --port 4979` in `viewer/`; a run with picks: `/?run=2026-11-18_000018_rule-sac-beam-assist-s1&tag=picked&ep=4`. The three SAC models needed to re-record picks are in the #72 worktree (`../FlyTracker-72/runs/2026-11-15_151701_sac-beam-assist-s{0,1,2}`), which is not in the repository: do not remove that worktree before copying them.

## Work Log
<!-- one `### <commit title>` per commit, written BEFORE the commit and staged with it -->

### feat: viewer에 seed 200개 측정 결과를 올리고 재생할 에피소드를 기준으로 고르기 (#79)
> why: the viewer's capture rate came from three seed-order episodes while the 200-seed numbers stayed in CSV files
#### Scope
Everything in this issue in one commit, the seed (this document, the registry row, the AGENTS.md pointer) included.
#### Changes
- `pick_seeds(rows)`: fastest, median and slowest among captured episodes by time (median = index `(n-1)//2`), the missed episode with the lowest seed, the episode with the most misfires; ties go to the lower seed; a criterion with no episode, or one pointing at a seed already picked, is dropped.
- `write_measured()` writes `{format, source, missTime, episodes: [{seed, captured, time, shots, misfires}]}`; `add_picked_episodes()` writes `episodes/picked/ep_00k.json`, adds manifest rows with `seed` and `pick`, replaces earlier picks, updates `episodeCount`.
- `publish_measured.py` stops without writing when the env options differ from the run's `config.json`, when `--aimer` does not match its `algo`, or when a re-recorded episode differs from its CSV row (captured, shots, misfires, time within 1 ms).
- Viewer as in Scope. Pick labels: 가장 빠름, 가운데, 가장 느림, 놓침, 오발 최다.
- Data written by the script: 200 rows × 4 rule-fly runs, 60 rows × 8 neural runs, 19 picked episodes (5, 4, 5, 5; s0's most-misfires episode was already its slowest or another pick). 40 files, 1.1 MB under `published/`.
#### Verification
- `uv run python -m pytest -q` → 223 passed (216 before; 7 new in `tests/test_measured.py`). The first run showed 47 failures because the worktree lacked `--extra neural` (`pyarrow`); after `uv sync --extra train --extra dev --extra neural` all pass.
- `npm run build --prefix viewer` → built. `dist/runs/index.json`: 12 runs with `measured`; rule-fly v0 198/200, mean time 4.8943, misfires 0.50; SAC s0/s1/s2 193, 193, 198 of 200 (584/600), mean time 3.0344, 3.3562, 2.6863 (mean 3.026), misfires 0.535, 0.89, 0.375 (mean 0.60); neural no-stimulus v0 59/60, 5.1102. These equal README "조준기 v0과 v1".
- Re-recording: all 19 picked seeds reproduced their CSV rows on this machine (the script would have stopped otherwise).
- ui-evidence on the built site (`vite preview`, port 4979), commit: uncommitted tree on ee4c5a1, serve check: the panel's first heading contains "측정":

| page | viewport | overflow | probes | console |
| --- | --- | --- | --- | --- |
| /?run=2026-11-18_000018_rule-sac-beam-assist-s1&tag=picked&ep=4 | 1600x900 | none | heading "에피소드 200개 측정"; 97% / 3.1초 / 0.89발; groups "1,000,000 step 3 / 3", "고른 에피소드 5개"; rows 가장 빠름 포획 1.2초, 가운데 포획 2.7초, 가장 느림 포획 9.6초, 놓침 시간 초과, 오발 최다 시간 초과 | favicon 404 (present on main), THREE.Clock deprecation warnings (present on main) |
| same | 390x844 (mobile, dpr 2) | none | same | THREE.Clock warnings only |

  Captures are in `.ui-evidence/run-picked/` (gitignored). Looked at: 1600 px (measured block above the list, picked rows with reasons, the missed episode playing).
- Not verified: the sidebar rate was not captured with a #72 group open (the value comes from the same `measured` summary checked in `index.json`); the 390 px capture was not looked at, only its overflow verdict; lint; light colour scheme.
#### Notes
- Episode sizes told to the user earlier ("0.9 to 2.9 MB each") were wrong for ordinary episodes: rule-fly episodes are 15 to 90 KB; only neural-fly (about 0.9 MB) and free-flight (2.7 MB) episodes are that large. All 1,238 published episodes total 87 MB.
- `--aimer` must be the folder whose name is in the run's `algo.model`; the check compares the whole `algo` block.

### merge: main을 #79 branch에 합치고 pointer 지우기 (#79)
> why: the branch was 19 commits behind main (up to PR #112); the user ordered the merge
#### Scope
- Merge commit. Conflicts: `AGENTS.md` (this branch's pointer removed), `docs/issues/README.md` (row done), `ui-text.glossary.md` (both sides kept), `README.md` (실행 패널: main's paragraph on the combination kept, this branch's sentences on the measured block and the picked group added), `viewer/src/components/Sidebar/Sidebar.jsx`, `viewer/src/components/RunPanel/RunPanel.jsx`.
#### Changes
- Sidebar: main's `RunRow` (combination letter, seed name, hover text) with the rate from `runRate(run)` instead of the last checkpoint.
- Run panel: main's combination block first, then the measured block where a measurement exists, else the checkpoint stats.
- The run meta line of this branch's old `RunRow` (algorithm and author under the name) is gone with main's row; main shows them on hover.
#### Verification
- `python -m pytest -q` on the merged tree: 308 passed, 1 skipped.
- `npm run build --prefix viewer`: built. `dist/runs/index.json`: 123 runs, 12 with `measured`; `rule-sac-beam-assist-s1` 193/200, mean time 3.3562, misfires 0.89, checkpoints `step_1000000` only (the `picked` tag is skipped).
- ui-evidence on the built site (`vite preview`, port 4979), commit 456798c plus the uncommitted merge, Chrome 158, serve check: title `FlyTracker` and an `aside` present:

| page | viewport | overflow | probes | console |
| --- | --- | --- | --- | --- |
| /?run=2026-11-18_000018_rule-sac-beam-assist-s1&tag=picked&ep=4 | 1600x900 | none | panel text: 실험 B, 초파리 규칙 초파리 v0, 조준기 학습한 조준기 v1 (모델 #51 실험 B, 학습 seed 1), 환경 버전 6, 기록 평가; "에피소드 200개 측정" 97% / 3.1초 / 0.89발; "1,000,000 step 3 / 3"; "고른 에피소드 5개" with 가장 빠름 포획 1.2초, 가운데 포획 2.7초, 가장 느림 포획 9.6초, 놓침 시간 초과, 오발 최다 시간 초과 | favicon 404, THREE.Clock deprecation warnings |
| same | 390x844 (mobile, dpr 2) | none | same | THREE.Clock warnings only |

  Captures in `.ui-evidence/run-merged/` (gitignored). Both were looked at: the combination block sits above the measured block, the picked rows show their reasons, the missed episode is selected.
- Not verified: the sidebar rate with the #72 group open (not captured); lint; light colour scheme; the measured block on a neural-fly run.
#### Notes
- Runs published after #79 was written (#88, #91, #101) have no `measured.json`; their sidebar rate still comes from the last checkpoint.
- Not reviewed by a second reader.

## Management Notes
### Follow-up Candidates
- Picked episodes for the neural-fly runs, if 36 MB is acceptable or episode files are made smaller first.
- `measured.json` for #69 (its rule-fly CSV has 200 rows) and a converter for the #51/#35 gate CSVs (no shots or misfires columns).
- Thinning checkpoints of training runs when publishing (the ten #51 runs are 3 to 5 MB each, 63 episodes per run).
- The toolbar still says "에피소드 4" for a picked episode; it could say the reason.
- A per-seed view of the measured rows (distribution of capture time) in the run panel.
### References
- `docs/issues/feature/72-feature-aimer-v1-sac-rule-trigger/data/README.md` (columns of the CSVs used here)
