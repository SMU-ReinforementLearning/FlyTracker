## 1번째 슬라이드 (주제)
발전하는 환경 속 초파리와 포획기의 적대적 학습

## 2번째 슬라이드 (환경 설명)

### 슬라이드 구성
환경(왼쪽) | 두 agent(초파리, 포획기)
<!-- 환경은 사진, 초파리는 확대한 사진, 포획기도 포획기만 캡쳐한 사진 -->

환경에 대한 설명
s_t = \Big[\ \underbrace{\mathbf{p}_f,\ \mathbf{d}_f,\ v_f,\ v^{*},\ \ell,\ \mathbf{c},\ \kappa,\ \rho_{t-1},\ \tau_r,\ \tau_c,\ \tau_b}_{\text{초파리 (22차원)}},\ \ \underbrace{\psi,\ \theta,\ \omega_\psi,\ \omega_\theta}_{\text{포획기 (4차원)}},\ \ \underbrace{\tau_s,\ h,\ \eta}_{\text{레이저 (3차원)}},\ \ \underbrace{\mathbf{a}_{t-1}}_{\text{직전 행동 (3차원)}},\ \ \underbrace{t}_{\text{경과 시간 (1차원)}}\ \Big]^{\top}
이거 katex로 렌더링한 수식
<!-- 이 수식에다가, 초파리가 관측하는 부분,, 포획기가 관측하는 부분 색칠한다. -->

<!-- (발표대본에 해당하는 설명 텍스트는 슬라이드에 넣지 않는다.) -->

### 발표대본

이 프로젝트는 두 agent가 한 환경에서 Markov game을 풀며 각자의 실력이 고도화되는 학습을 염두에 두고 환경을 만들었다.
~ 사이즈의 방, 바닥에 고정된 포획기, 포획기는 소파리 사살, 초파리는 최대한 오래 생존 이 목표
이 Markov game을 진행하려면, 두 agent가 먼저 어느 정도 실력을 갖춰야 하고, 환경도 자리가 잡혀야 한다. 
환경을 점점 어렵게 만들며 상대방을 고정하고 부분 관측 mdp를 푸는 데 까지 진행했다.


## 3번째 슬라이드 (초파리와 포획기의 Markov game)

### 슬라이드 구성

바깥 고리(환경 버전 1 ~ 7) 안에 「부분 관측 Markov 게임을 위한 부분 관측 MDP」 상자를 둔 다이어그램
왼쪽 줄기: 초파리 전략 고정 → 포획기의 POMDP → SAC → 포획기 v2
오른쪽 줄기: 포획기 전략 고정 → 초파리의 POMDP → 진화 전략 → 학습 초파리(개발 중)

### 발표 대본


## 4번째 슬라이드 (실험과 web viewer)

### 슬라이드 구성

web viewer(화면 캡쳐) 사진

vast.ai 임대 gpu에서 실험을 진행하고, 깃헙 에피소드 디렉토리에 푸시하면, 웹 뷰어에 업데이트 되는 다이어그램

### 발표 대본

개인이 가진 gpu나 vast.ai 임대 gpu에서 실험을 진행하고, 깃헙 에피소드 디렉토리와 연동된 웹 뷰어로 눈으로 보면서 진행했다

## 5번째 슬라이드 (포획기 개요)

### 슬라이드 구성

(위) ![alt text](image.png)(의 오른쪽 연속 행동 그래프만)
(그 밑, 행동) a_t = \Big[\ \underbrace{u_\psi,\ u_\theta}_{\text{회전 (2차원)}},\ \ \underbrace{u_f}_{\text{발사 (1차원)}}\ \Big]^{\top},\qquad u_\psi,\ u_\theta,\ u_f \in [-1,\ 1]
(그 밑, 부분관측) o_t = \Big[\ \underbrace{b,\ \mathbf{c},\ r,\ \mathbf{e}}_{\text{지금 보이는 초파리 (6차원)}},\ \ \underbrace{\mathbf{w},\ \mathbf{l},\ \tau_m}_{\text{기억 장치의 값 (6차원)}},\ \ \underbrace{\sin\psi,\ \cos\psi,\ \theta,\ \omega_\psi,\ \omega_\theta,\ \tau_s}_{\text{포획기 상태 (6차원)}}\ \Big]^{\top} \in \mathbb{R}^{18}


### 발표대본 
포획기에 대한 간략한 설명 써줘

## 6번째 슬라이드 (sac 알고리즘)

### 슬라이드 구성
![alt text](image-1.png)

### 발표 대본 
sac 5 네트워크에 대한 구조 간략히,
actor가 내놓는 값, 
critic이 내놓는 값, 
critic의 학습 방식, 
행동할 땐 actor만 쓴다


## 7번째 슬라이드 (변천사)

### 슬라이드 구성
![alt text](image-2.png)

### 발표 대본
포획기의 행동은 보이지 않는 초파리를 찾는 탐색, 조준점을 일치시키는 조준, 발사 할 지 말지 결정하는 세 부분으로 나뉘었음.

## 8번째 슬라이드 (첫번째 난관)

### 슬라이드 구성
(왼쪽)![alt text](image-3.png)( 첫번째열 부터 환경 버젼 4까지 크게 동그라미 친 모습) (오른 쪽) https://flytracker-ewk.pages.dev/?run=2026-11-15_220345_sac-fs1-s0-v3&tag=step_1000000&ep=5의 #root > div > main > div > div, #root > div > main > div > div 는 80배율 말고 초파리 보이는배율로


### 발표 대본 
소금을 발사하는 산탄을 가정하고 조준선 3도 이내 0.2초 유지를 만들었는데, 너무 쉬워서 
레이져 방식을 도입해 학습시켰더니 포획률이 바닥을 쳤다. 

## 9번째 슬라이드 (feedforward를 통한 해결)

### 슬라이드 구성
(왼쪽)C:/Users/neighbor/Documents/Code/Github/FlyTracker-106/docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.md:560 · 결과 › 포획기 › 규칙 기반 포획기 › 코드 1 · "\begin{aligned}" (오른 쪽)C:/Users/neighbor/Documents/Code/Github/FlyTracker-106/docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.md:578 · 그림 4 aim-rule.svg › axes_1 · 그래프 영역 · 가로 50% 세로 50%

### 발표 대본
원인은 조준 오차에 비례해 feedback만으로 속도를 내는 방식이었다. 
포획기에 기억을 주고 초파리만큼의 속도를 기본으로 내고, 조준 오차만큼 추가로 속도를 더하게 했더니 해결되었습니다.

## 10번째 슬라이드 (두번째 난관)
### 슬라이드 구성
(왼쪽) C:/Users/neighbor/Documents/Code/Github/FlyTracker-106/docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.md:522 · 그림 3 aimer-history.svg › axes_1 · 그래프 영역 · 가로 50% 세로 49% (환경 버젼 5 열부터 6까지 동그라미 크게 친 것)
(오른쪽 ) https://flytracker-ewk.pages.dev/?run=2026-11-17_201645_neural-nostim-sac-beam-assist-s1&tag=step_1000000&ep=3 (#root > div > main > div > div)
### 발표 대본
이번엔 탐색 이후 조준까지 학습시켜보려고 했는데, 원하는 만큼의 성능이 나오지 않았습니다.
원인은 포획기가 내는 행동의 단위가 초파리의 크기와 거리에 비해 너무 거칠다는 것 이었습니다.

## 11번째 슬라이드 (행동을 가속도로 바꾸어 해결)
### 슬라이드 구성
 https://flytracker-ewk.pages.dev/?run=2026-11-18_000038_rule-sac-beam-assist-s2&tag=picked&ep=5  (#root > div > main > div > div)
여기에 비슷한 방식으로 이전 스템의 속도를 계승하고, 다음 스텝엔 그 속도를 얼만큼 수정할 지, 행동으로 가속도를 내게 했더니 개선되었습니다.
feedforward feedback과 같은 맥락이며, 딥러닝의 residual connection과 같다는 생각이 들었습니다.

## 12번째 슬라이드 (초파리 개요)
<!-- 초파리 부분은  file:///C:/Users/neighbor/Documents/%EC%B9%B4%EC%B9%B4%EC%98%A4%ED%86%A1%20%EB%B0%9B%EC%9D%80%20%ED%8C%8C%EC%9D%BC/FlyTracker-fly-slides-v9.pdf 내용 참고-->

### 슬라이드 구성
(왼쪽) C:/Users/neighbor/Documents/Code/Github/FlyTracker-106/docs/issues/docs/106-docs-env-aimer-work-summary/env-aimer-summary.md:232 · 환경 › 관측 › 초파리 › 코드 1 · "\begin{aligned}", (오른쪽) 초파리 뇌 신경 사진

### 발표 대본
초파리는 3가지가 개발되었다.
논문의 초파리 행동 특성에 따른 규칙 기반 초파리, 
초파리 뇌 지도에서 비행과 도피 관련된 신경망과 가중치를 복제한 신청 초파리,
신경 초파리의 신경 활성 가중치를 학습으로 재구성한 학습 초파리이다.

## 13번째 슬라이드 (규칙 초파리)
### 슬라이드 구성
(왼쪽) 규칙 초파리 단독 비행 애니메이션(꺾이는 것도)
오른쪽(평시 비행 · 구간
정하기
직선으로 얼마나 날지 뽑습니다. 짧은 구간이 자주
나오고, 긴 구간에는 평균 속도를 더 높게 둡니다.
방향 전환 · 급선회 구간 끝에 이르면 방향을 크게 틉니다. 위아래 방향에도
작은 변화를 줘 3차원으로 날게 했습니다.
위협 판단 · 거리와
빔 접촉
포획기가 가까운 상태에서 거리가 빠르게 줄거나 0.35 m
안에 들면 회피가 시작됩니다. 발사 중인 빔에 닿아도
같은 회피 규칙을 사용합니다.
회피 동작 · 지연 후
방향과 속력 변경
위협 판단 뒤 0.06초가 지나면 방향을 틉니다. 이후 0.3초
동안 목표 속력을 평시의 1.6배로 높입니다.) 이 조건 명사형으로 구체적으로 수치로 밝힌 표
(하단) 참고 논문 인용문

### 발표 대본

간략한 설명
## 14번째 슬라이드 (신경 초파리)

### 슬라이드 구성 
12번째와 비슷한 구성, 내용은 file:///C:/Users/neighbor/Documents/%EC%B9%B4%EC%B9%B4%EC%98%A4%ED%86%A1%20%EB%B0%9B%EC%9D%80%20%ED%8C%8C%EC%9D%BC/FlyTracker-fly-slides-v9.pdf 표 참고

### 발표 대본
마찬가지로 간략한 설명

## 15번째 슬라이드 (학습 초파리)

### 슬라이드 구성
12번째 슬라이드와 비슷한 구성, file:///C:/Users/neighbor/Documents/%EC%B9%B4%EC%B9%B4%EC%98%A4%ED%86%A1%20%EB%B0%9B%EC%9D%80%20%ED%8C%8C%EC%9D%BC/FlyTracker-fly-slides-v9.pdf 참고, 
sac 포획기 새로 학습했다는 내용은 빼고, 진화 학습 전략으로 만들었다고 .
영상은 바닥에 계속 부딛히는 모습

### 발표 대본
학습 초파리는 미리 정한 기준선을 넘지 못해 계속 개발중이라고, 
벽과 바닥을 계속 치는 이유와 배운 점

## 16번째 슬라이드 (세 초파리의 한계)

### 슬라이드 구성
file:///C:/Users/neighbor/Documents/%EC%B9%B4%EC%B9%B4%EC%98%A4%ED%86%A1%20%EB%B0%9B%EC%9D%80%20%ED%8C%8C%EC%9D%BC/FlyTracker-fly-slides-v9.pdf
의 표 깔끔한 명사형으로 만들어줘

### 발표 대본

적절히 써줘
