# Issue Management Documents — Master Registry

One row per management document, added in the same commit that creates the doc.

| Issue | Doc | Status | Summary |
| --- | --- | --- | --- |
| #1 | docs/issues/feature/1-feature-env-viewer-skeleton.md | done | 강화학습 환경과 에피소드 viewer 뼈대 |
| #3 | docs/issues/docs/3-docs-aim-point-ballistics.md | done | 조준점 계산과 탄속 가정 정리 |
| #4 | docs/issues/feature/4-feature-fly-alarm-state.md | done | 초파리 행동을 평시와 비상시로 나누기 |
| #7 | docs/issues/feature/7-feature-fixed-turret.md | done | 조준기를 위치가 고정된 포대로 바꾸기 |
| #9 | docs/issues/feature/9-feature-fly-realism-search.md | done | 초파리 비행을 문헌값에 맞추고 조준기 탐색 넣기 |
| #11 | docs/issues/feature/11-feature-fly-model.md | done | viewer에서 초파리를 실제 모양으로 그리기 |
| #13 | docs/issues/feature/13-feature-detection-model.md | paused | 조준기 관측에 초파리 검출 모델 넣기 |
| #15 | docs/issues/docs/15-docs-readme-structure-episode.md | done | README에 저장소 구성과 에피소드 기록 설명 넣기 |
| #18 | docs/issues/refactor/18-refactor-viewer-css-modules.md | done | viewer 스타일을 CSS module로 나누기 |
| #19 | docs/issues/docs/19-docs-readme-baseline-vs-rl.md | done | README에 기준선과 강화학습의 차이 넣기 |
| #21 | docs/issues/docs/21-docs-readme-env-train-viewer.md | done | README를 환경, 학습 코드, viewer로 나눠 다시 쓰기 |
| #22 | docs/issues/feature/22-feature-publish-runs-cloudflare.md | done | 학습 결과를 저장소에 올려 Cloudflare viewer에서 재생하기 |
| #25 | docs/issues/docs/25-docs-readme-agent-tools.md | done | README의 agent 안내를 Claude Code 외 도구에도 맞게 고치기 |
| #27 | docs/issues/feature/27-feature-viewer-run-browser.md | done | viewer 실행 목록을 issue별로 묶고 학습 곡선과 에피소드 격자 넣기 |
| #29 | docs/issues/fix/29-fix-viewer-episode-list.md | done | viewer 실행 패널의 에피소드를 checkpoint별 세로 목록으로 바꾸기 |
| #31 | docs/issues/feature/31-feature-neural-flight.md | in progress | Optional local neural flight and virtual stimulus |
| #32 | docs/issues/docs/32-docs-readme-state-reward.md | done | README에 state와 R 항목 설명 넣기 |
| #34 | docs/issues/feature/34-feature-fly-vs-aimer-env.md | done | 조준기와 초파리를 번갈아 학습하는 환경 만들기 |
| #35 | docs/issues/feature/35-feature-sac-aimer-training.md | done | SAC로 조준기 학습하기 |
| #36 | docs/issues/docs/36-docs-readme-aimer-side.md | done | README에서 조준기 쪽 state와 R을 공통 부분과 나누기 |
| #42 | docs/issues/feature/42-feature-laser-hit-capture.md | done | 포획 조건을 레이저 명중으로 바꾸기 |
| #44 | docs/issues/chore/44-chore-sac-v3-episodes.md | done | 학습한 조준기로 돌린 버전 3 에피소드 올리기 |
| #45 | docs/issues/feature/45-feature-laser-tracking-baseline.md | done | 레이저 포획 조건에서 통하는 조준기 기준선 만들기 |
| #47 | docs/issues/feature/47-feature-viewer-issue-info.md | done | viewer issue 페이지에 실험 정보 보여 주기 |
| #49 | docs/issues/feature/49-feature-laser-beam-reward.md | done | 레이저 명중에 맞춰 조준기 보상 바꾸기 |
| #51 | docs/issues/feature/51-feature-sac-laser-training.md | done | 레이저 명중 조건에서 SAC로 조준기 다시 학습하기 |
| #54 | docs/issues/fix/54-fix-run-created-at-kst.md | done | #51 실행의 만든 시각을 한국 시각으로 고치기 |
| #57 | docs/issues/docs/57-docs-readme-neural-fly-sources.md | done | README에 신경 초파리 출처 적기 |
| #59 | docs/issues/feature/59-feature-neural-fly-learning.md | done | 실측 보정과 신경 초파리 순차 학습 및 viewer 재생 기록 |
| #61 | docs/issues/chore/61-chore-neural-fly-sac-episodes.md | done | 신경망 초파리와 SAC 조준기 대결 에피소드 올리기 |
| #62 | docs/issues/feature/62-feature-issue-page-owner-split-provenance.md | done | issue 화면을 초파리, 조준기, 환경으로 나누고 항목마다 바꾼 issue 보여 주기 |
| #64 | docs/issues/feature/64-feature-bundled-neural-flight.md | in progress | 신경 비행 코드와 자료를 저장소에 포함 |
| #66 | docs/issues/chore/66-chore-kit-issue-metadata.md | done | issue에 type, label, 담당자를 채우도록 agent-workflow-kit 올리기 |
| #69 | docs/issues/feature/69-feature-aimer-fire-action-misfire.md | done | 조준기에 레이저 발사 행동과 오발 측정 넣기 |
| #70 | docs/issues/docs/70-docs-readme-aimer-state-date.md | done | README의 조준기 state 기준 날짜 고치기 |
| #73 | docs/issues/docs/73-docs-sac-concepts-qna.md | done | SAC 개념을 쉬운 문답으로 정리하기 |
| #72 | docs/issues/feature/72-feature-aimer-v1-sac-rule-trigger.md | done | SAC 조준기를 환경 버전 6에 세우고 조준기 v1로 정하기 |
| #77 | docs/issues/feature/77-feature-issue-lineage-map.md | done | viewer 첫 화면에 issue 계보 넣고 사이드바 실행을 조건으로 묶기 |
| #79 | docs/issues/feature/79-feature-viewer-measured-results-picked-episodes.md | done | viewer에 seed 200개 측정 결과를 올리고 재생할 에피소드를 기준으로 고르기 |
| #80 | docs/issues/feature/80-feature-lineage-version-change-visibility.md | done | 계보에서 버전과 변경점이 한눈에 보이게 하기 |
| #81 | docs/issues/feature/81-feature-sidebar-lane-sections.md | done | 사이드바의 issue 묶음을 초파리, 조준기, 환경으로 나누기 |
| #82 | docs/issues/docs/82-docs-aimer-history.md | done | 조준기 변천사 문서로 정리하기 |
| #88 | docs/issues/feature/88-feature-aimer-accel-action-sac-fire.md | in progress | 조준기 행동을 각가속도로 바꾸고 SAC로 조준과 발사 학습하기 |
| #91 | docs/issues/feature/91-feature-fly-laser-startle-misfire-kinds.md | done | 레이저에 맞은 초파리가 놀라게 하고 오발을 종류별로 세기 |
| #92 | docs/issues/feature/92-feature-viewer-combination-table.md | done | viewer에서 실행의 초파리, 조준기, 환경 조합을 표로 보여 주기 |
| #94 | docs/issues/feature/94-feature-publish-training-runs-mark-eval.md | done | 각가속도 조준기(#88)의 학습 실행 15개를 올리고 viewer에서 학습 실행과 평가 실행 구분하기 |
| #95 | docs/issues/feature/95-feature-viewer-draw-shots-and-hits.md | done | viewer에서 레이저를 쏘는 발과 명중을 조준선과 다르게 그리기 |
| #96 | docs/issues/feature/96-feature-viewer-minimal-scrollbar.md | done | viewer 스크롤바를 브라우저 기본 모양 대신 가늘고 옅게 그리기 |
| #101 | docs/issues/feature/101-feature-sac-aim-fire-env7.md | in progress | 환경 버전 7에서 SAC로 조준과 발사 학습하기 |
| #103 | docs/issues/feature/103-feature-aimer-v2-finetune-env7.md | in progress | 조준기 v2를 환경 버전 7에서 fine-tuning하기 |
| #106 | docs/issues/docs/106-docs-env-aimer-work-summary.md | done | 환경 구축과 조준기 학습을 쉬운 말로 정리한 문서 만들기 |
| #85 | docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis.md | done | 정책 혼자 조종한 SAC 조준기가 빔 2~5 mm에서 멈추는 원인 재기 |
| #108 | docs/issues/feature/108-feature-shot-phase-aimer-net.md | in progress | 쏘는 동안만 조준을 맡는 네트워크를 학습해 조준기 v2에 붙이기 |
| #114 | docs/issues/docs/114-docs-slides-outline.md | done | 발표 슬라이드 구조 잡기 |
| #116 | docs/issues/docs/116-docs-env-aimer-summary-state-obs-fix.md | done | 환경과 포획기 정리 문서의 state, 관측, 판정 설명 고치기 |
