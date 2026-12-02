# 116 환경과 포획기 정리 문서의 state, 관측, 판정 설명 고치기

## Document Relations
- Issue: #116
- Branch: `116-docs-env-aimer-summary-state-obs-fix`
- Umbrella: (none)
- Status: done
- Follows: #106 (the manuscript `docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.md` was merged there; these edits were made in its worktree after the merge)

## Summary
Carries the manuscript edits made after #106 merged onto main: the state, observation, reward, SAC and judgment sections of the env/aimer summary are corrected and extended. The aimer's memory values are no longer listed as environment state; they are described as a rule-based memory device owned by the aimer.

## Goal
Land the post-merge edits of the #106 manuscript and its two ledgers on main so the served page, the PDF source and the repo agree.

## Scope
- `docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.md`
- `docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.terms.md`
- `docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.facts.md`

## Out Of Scope
- Code changes. No file under `flytracker/` or `viewer/` is touched.
- The PDF export (kept outside the repo, rebuilt only on request).
- Open items inherited from #106: `figures/fly-brain.png` usage terms, cold-reader pass on the final manuscript, teammate check of the neural-fly equations.

## Done Criteria
- [x] The three files on this branch equal the working copy of the #106 worktree (2026-12-02 KST)
- [x] No code changed, so `uv run pytest` is not needed (2026-12-02 KST)

## Current State
Done. The edits are committed and the pointer line is removed; the PR follows this commit.

## Work Log
<!-- one `### <commit title>` per commit, written BEFORE the commit and staged with it -->

### chore: 환경과 포획기 정리 문서의 state, 관측, 판정 설명 고치기 (#116)
> why: issue registered, branch and worktree created, this document seeded
#### Scope
Management document, registry row, AGENTS.md pointer.
#### Changes
Seeded by `issue-start`; sections filled in.
#### Verification
None needed.
#### Notes
Priority left unset: presentation-document wording, nothing depends on it.

### docs: 기억을 포획기의 기억 장치로 고쳐 쓰고 state, 관측, 판정 설명 보태기 (#116)
> why: after #106 merged, the user reviewed the manuscript and asked for these corrections; they existed only as uncommitted edits in the #106 worktree
#### Scope
The manuscript and its term and fact ledgers.
#### Changes
- Removed the opening paragraph (date range, issue-number note).
- State: the vector now lists the rule fly's 22 dimensions, laser 3, previous action 3, elapsed time 1. The aimer's memory values (last seen position, time since seen, target angular rate) are no longer state; they are described as values held by the aimer's memory device, with the reason. Added what is left out of state (memory device values, RNG state, cumulative shot counts) and what the neural fly's circuit state holds.
- Observation: split into "fly seen now" 6, "memory device values" 6, "aimer state" 6; added which state variables are hidden and why that matters. The fly's beam-contact symbol is now β, not h.
- Reward: discounting (0.99), the 10 s limit treated as truncation, how the action-change penalty is computed.
- SAC: the target formula now includes the entropy term; α and its target value added; s in the formula is the observation.
- Judgment: per-judgment table of baseline and rules, what P does and does not say, per-attempt table of observation and action.
- Limits: three more unmeasured items (a model with memory, retraining variance, objective versus score).
- Ledgers: "기억 장치" term added, 관측 and state lines updated.
#### Verification
`git diff` against the #106 worktree's working copy is empty for the three files, apart from one trailing space removed here. Rendering of the changed equations on the served page was not re-checked in this session.
#### Notes
Some of these edits were made by a parallel session in the same worktree; they are carried as found.

### chore: 문서 수정을 마치고 pointer 줄 지우기 (#116)
> why: the base branch takes changes only through PRs, so the pointer must leave in the branch's last commit
#### Scope
`AGENTS.md`, registry row, this document.
#### Changes
Pointer line removed; registry row and Status set to done.
#### Verification
`git diff` of `AGENTS.md` shows the one removed line only.
#### Notes
None.

## Management Notes
### Follow-up Candidates
- Decide whether the two POMDP sentences in the 환경 section stay.
- Say in one or two sentences why the memory device is a fixed rule.
- Use w instead of ω_초파리 in the aiming-rule equation.
### References
- #106, PR #109
