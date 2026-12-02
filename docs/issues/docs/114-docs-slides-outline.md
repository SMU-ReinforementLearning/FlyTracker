# 114 발표 슬라이드 구조 잡기

## Document Relations
- Issue: #114
- Branch: `114-docs-slides-outline`
- Umbrella: (none)
- Status: done

## Summary
Holds the slide-by-slide outline and the speaking script for the team's 7-minute presentation. The deck itself is built in a separate repository (`lhk0721/slide-studio`, session `flytracker`, issue #35 there) from this outline.

## Goal
Give the presentation outline a tracked home in the repo so the slide structure can be drafted and reviewed, and keep the script next to it.

## Scope
- `docs/issues/docs/114-docs-slides-outline/slides-outline.md` — the outline: per slide, what goes on it and the draft script. Written by the user.
- `docs/issues/docs/114-docs-slides-outline/slides-script.md` — the script polished for speaking, one section per slide with its time.
- `docs/issues/docs/114-docs-slides-outline/image*.png` — the four figures the outline points at (copies of #106 figures).

## Out Of Scope
- Building the deck. It lives in `lhk0721/slide-studio` (`app/src/sessions/flytracker/`).
- New figures for the slides. The deck draws its own.

## Done Criteria
- [x] `slides-outline.md` lists every slide with its title and what goes on it
- [x] the user has approved the outline (asked for commit and merge on 2026-12-02)

## Current State
2026-12-02: the outline has 16 slides and the deck built from it is merged in slide-studio (PR #36 there). `slides-script.md` holds the polished script, 6 min 30 s by its own per-slide times. Nothing is pending in this issue. If the deck's slide titles change again, the outline headings for slides 9 and 11 still carry the earlier names ("feedforward를 통한 해결", "행동을 가속도로 바꾸어 해결") while the deck says "'기본값 + 보정' 구조로 해결" and "각가속도 행동으로 해결".

## Work Log
<!-- one `### <commit title>` per commit, written BEFORE the commit and staged with it -->

### docs: 발표 슬라이드 구조와 발표 대본 쓰기 (#114)
> why: the team presentation needed its slide structure and script written down before and while the deck was built
#### Scope
The outline, the polished script, the four figures the outline references, this document and the registry row.
#### Changes
- `slides-outline.md`: the user's outline, 16 slides. The agent renumbered the headings to "N번째 슬라이드 (name)" after a new slide 3 (초파리와 포획기의 Markov game) was inserted, added that slide's composition lines, and shifted the two "11번째와 비슷한 구성" references to 12. The script text under each slide is the user's and was left as written.
- `slides-script.md`: new. The outline's script rewritten for speaking (합니다체), with a time per slide. Slides 3, 4, 5, 6, 13, 14, 15, 16 had no script or only a "write this" note in the outline, so those sections are newly written. Numbers come from the deck and from the #106 summary document.
- `image.png`, `image-1.png`, `image-2.png`, `image-3.png`: the figures the outline links to.
- Registry row added in `docs/issues/README.md`. The AGENTS.md pointer line was never committed, so there is none to remove.
#### Verification
- Outline headings listed with `Select-String '^## '`: 1 through 16 in order, no gaps.
- `slides-script.md` checked with the ko-writing `check.py`: no banned patterns; the mixed sentence endings it reports are the two document-style intro lines against the spoken script, which is intended.
- Per-slide times in the script sum to 390 s.
#### Notes
- The script's slide 15 sentence about why the learned fly hugs the floor (boundary penalty 0.00165 against a survival score of at most 1) is the agent's reading of the two numbers, worded as "~로 보고 있습니다". The team should confirm or replace it.
- Docs-only work; `uv sync` was not run in this worktree.

## Management Notes
### Follow-up Candidates
- Align the outline's slide 9 and 11 names with the deck titles if the outline is kept as the source.
### References
- Deck: https://github.com/lhk0721/slide-studio/pull/36
- Source of the fly slides' content: `FlyTracker-fly-slides-v9.pdf` (shared in chat, not in the repo)