# 03 팀원용. 카메라의 결정과 Markov decision process

> [03 문서](03-camera-mdp.md)를 수업에서 배운 Markov decision process에 맞대어 풀어 쓴 글입니다. [02 팀원용](../02/02-fly-markov-process-team.md)에 이어집니다. 증명은 빼고 그림으로 설명합니다.

## 1. 한눈에 보기

02 팀원용까지는 카메라가 물리법칙대로만 돌았습니다. 이 글은 카메라를 조종하는 agent를 더합니다. agent가 고르는 것은 카메라의 각가속도이고, 이것이 action입니다.

그러면 수업의 Markov decision process를 우리 문제로 옮길 수 있습니다. 짝은 다음과 같습니다.

| 수업 | 이 글 |
|---|---|
| state 몇 개 | 방향, 각속도, 초파리의 위치와 속도를 묶은 것과 $s_{\mathrm{end}}$ |
| action 몇 개 | 끊김 없이 이어진 각가속도 |
| 시각 $t$ | 결정 시각 $n\Delta$ |
| $\pi(a\mid s)$ | action의 구역에 매긴 확률 $\pi(H\mid s)$ |
| $\mathcal P^a_{ss'}$ | 다음 state의 구역에 매긴 확률 $\mathcal P^a(s,F)$ |
| $\mathcal R^a_s$와 $G_t$ | $\mathcal R^a_s$와 $G_n$ |
| Bellman 식과 value iteration | 같은 식과 같은 되풀이. 합이 적분으로 바뀜 |

![그림 1. 유향그래프와 kernel](figures/03-fig13-graph-and-kernel.svg)

> 그림 1. 왼쪽은 수업의 유향그래프이고, state에서 action을 거쳐 다음 state로 가는 간선마다 수가 붙습니다. 오른쪽은 03 문서의 그림이고, state 하나에서 action의 구역과 다음 state의 구역에 수가 붙습니다.

## 2. agent와 state

방과 카메라와 초파리는 02 팀원용과 같습니다. 달라진 것은 agent가 결정할 때마다 각가속도를 고른다는 것입니다.

이 글의 전제는 네 가지입니다. 02 팀원용의 전제를 action에 맞게 고쳤습니다.

1. 지금의 상황으로 주어지는 것은 화면에 들어온 공간, 카메라의 각속도, 그 안의 초파리의 위치와 속도뿐입니다.
2. 그 뒤가 어떻게 이어질 수 있는지는 지금의 상황과 그동안 고른 action만으로 정해집니다.
3. 카메라는 물리법칙만 따릅니다. 방향과 각속도가 같고 그동안의 각가속도가 같으면, 그 뒤의 방향과 각속도도 같습니다.
4. 초파리의 그 뒤는 여러 가지일 수 있고, 그 확률은 지금의 상황과 그동안의 카메라의 움직임만으로 정해집니다.

넷 모두 이 글이 두는 가정입니다. 2와 4에는 그 앞이 어땠는지와 지금이 언제인지가 끼어들지 않습니다.

state에 각속도를 담는 까닭은 그림 하나로 보입니다. 같은 방향을 보고 같은 action을 골라도, 각속도가 다르면 1초 뒤의 방향이 다릅니다.

![그림 2. 같은 방향, 다른 각속도](figures/03-fig01-same-direction.svg)

> 그림 2. 두 운동이 같은 방향에서 같은 각가속도 $0$을 유지합니다. 각속도가 달라서 그 뒤에는 서로 다른 방향에 놓입니다.

그래서 카메라의 state에는 방향과 각속도를 함께 담습니다. 01 팀원용의 한쪽으로만 도는 카메라, 02 팀원용의 초파리의 속도와 같은 까닭입니다. 각가속도는 agent가 고르는 action이라 state에 넣지 않습니다.

카메라의 각속도를 $w$로 적으면 state는 다음과 같습니다. 초파리가 화면 밖으로 나간 뒤의 state $s_{\mathrm{end}}$도 그대로 둡니다.

$$s=(s_{\mathrm{cam}},\,w,\,s_{\mathrm{fly}})$$

## 3. 결정 시각

agent는 지금의 state를 보고 action을 고른다고 둡니다. 고르는 규칙은 늘 같은 action을 고를 수도 있고, action을 확률로 뽑을 수도 있습니다. 확률로 뽑는 까닭은 학습 중의 탐색에 있고, 학습 방법을 다루는 문서에서 다룹니다.

이 규칙을 연속 시간의 매 순간 따른다고 하면 문제가 생깁니다. 먼저 확률로 뽑는 경우입니다. 짧은 동안에는 state가 거의 같아서 매 순간 새로 뽑은 각가속도는 서로 상관이 없고, 쌓인 변화는 그 평균으로 모입니다. 큰 수의 법칙과 같은 일이라, 뽑기의 확률은 아무 일도 하지 않게 됩니다.

![그림 3. 잘게 나눌수록 평균으로 모이는 운동](figures/03-fig02-averaging.svg)

> 그림 3. 회색 선 하나가 운동 하나에서 쌓인 각속도의 변화이고, 파란 선이 평균입니다. 새로 뽑는 조각을 잘게 나눌수록 운동들이 평균으로 모입니다.

다음은 늘 같은 action을 고르는 경우입니다. 고르는 action이 state에 따라 끊어지며 바뀌면, 그 규칙을 매 순간 따르는 운동이 없을 수 있습니다.

예를 들어 yaw의 각속도가 양수이면 줄이고, $0$ 이하이면 늘리는 규칙을 봅니다. 각속도가 $0$이면 규칙은 늘리라고 하지만, 양수가 되는 순간 줄이라고 합니다. 그래서 $0$에서 출발해 이 규칙을 매 순간 따르는 운동은 없습니다.

![그림 4. 끊어지며 바뀌는 규칙](figures/03-fig14-switching-rule.svg)

> 그림 4. 가로는 시간, 세로는 yaw의 각속도입니다. $0$ 위에서는 규칙이 아래로, $0$이거나 그 아래에서는 위로 밀어서, $0$에서 출발해 이 규칙을 따르는 곡선은 없습니다.

그래서 결정은 서로 떨어진 시각에만 하고, 그 사이에는 고른 action을 유지합니다. 그러면 어떤 규칙이든 그 규칙대로 운동이 정해집니다. 03 문서는 결정 사이의 간격을 일정한 $\Delta$로 둡니다.

![그림 5. 결정 시각과 유지되는 action](figures/03-fig03-decision-times.svg)

> 그림 5. 세로 점선이 결정 시각이고, 위의 계단이 그때 고른 action, 아래의 곡선이 state입니다. action은 결정 시각에만 바뀌고, state는 그 사이에도 끊김 없이 움직입니다.

$n$번째 결정 시각 $n\Delta$의 state와 action을 $S_n$, $A_n$으로 적습니다. 01 팀원용의 $S_t$를 결정 시각에서 본 것입니다. 시뮬레이터로 치면 `step(a)` 한 번이 한 간격이고, action을 $\Delta$초 동안 유지한 뒤의 state를 돌려받습니다.

시간을 이렇게 쪼개도 버리는 것은 없습니다. agent가 실제로 그렇게 결정하기 때문입니다. 그러나 state를 칸으로 쪼개면 사정이 다릅니다. 같은 칸 안에서도 각속도가 다른 state들은 다음 결정 시각에 서로 다른 칸으로 가서, 칸만 알아서는 다음 칸의 확률이 정해지지 않습니다.

![그림 6. 시간을 쪼갤 때와 state를 쪼갤 때](figures/03-fig04-time-vs-state-split.svg)

> 그림 6. 왼쪽은 시간을 쪼갠 것이고, 결정 시각마다 state가 하나씩 놓입니다. 오른쪽은 state를 칸으로 쪼갠 것이고, 같은 칸 안의 두 state가 다음 결정 시각에 서로 다른 칸으로 갑니다.

그래서 시간은 쪼개되 state는 쪼개지 않습니다. state를 칸으로 쪼개는 것은 세계의 정보를 버리고 근사하는 일입니다.

## 4. Policy

policy는 state마다 action의 확률을 주는 규칙입니다. 각가속도는 끊김 없이 이어진 값이라, action 하나가 뽑힐 확률은 $0$일 수 있습니다. 그래서 02 팀원용에서 state에 그랬던 것처럼, 확률을 action의 구역에 얹습니다.

지금 $s$에 있을 때 고른 action이 구역 $H$ 안에 들 확률을 $\pi(H\mid s)$로 적습니다. 이 확률은 지금의 state만으로 정해지고, 그 전에 어디를 거쳐 왔는지와 몇 번째 결정인지에는 달려 있지 않습니다.

![그림 7. state 하나에서 action의 구역으로](figures/03-fig05-policy.svg)

> 그림 7. 왼쪽 세로선이 state의 공간, 오른쪽 세로선이 action의 공간입니다. state $s$에서 뽑힌 action 가운데 구역 $H$에 드는 것들의 확률이 $\pi(H\mid s)$입니다.

action이 몇 개뿐이면 구역의 확률은 그 안의 action마다의 확률을 더한 것입니다.

$$\pi(H\mid s)=\sum_{a\in H}\pi(a\mid s)$$

그래서 이 꼴은 수업의 $\pi(a\mid s)$와 같은 것을 적습니다. 늘 같은 action을 고르는 policy는 그 action 하나에 확률 $1$을 줍니다.

이렇게 state 하나에서 구역마다 확률을 주는 꼴을 kernel이라 합니다. 수업에서 state마다 action의 확률을 한 줄로 적던 것을 끊김 없는 공간으로 넓힌 것이고, 02 팀원용의 $\mathcal P_u(s,F)$도 같은 꼴입니다.

## 5. 전이

state $s$에서 action $a$를 골라 $\Delta$초 동안 유지하면 다음 결정 시각의 state가 정해집니다. 카메라 쪽은 고등학교 물리의 등가속도 운동이고, yaw와 pitch마다 다음과 같습니다.

$$w'=w+a\Delta,\qquad s'_{\mathrm{cam}}=s_{\mathrm{cam}}+w\Delta+\tfrac12a\Delta^2$$

pitch는 한계에 닿으면 바깥쪽으로 더 가지 않는다고 둡니다. 이것은 03 문서가 고른 규칙입니다.

![그림 8. 한 간격 동안의 yaw와 pitch](figures/03-fig06-yaw-pitch.svg)

> 그림 8. 가로가 한 간격이고, 왼쪽이 yaw, 오른쪽이 pitch입니다. 각가속도를 유지하면 방향은 매끄럽게 휘고, pitch는 한계에 닿은 뒤 그 높이에 머뭅니다.

초파리 쪽은 02 팀원용처럼 확률로 퍼집니다. 간격 중간에 초파리가 화면을 나가면, 다음 결정 시각의 state는 $s_{\mathrm{end}}$입니다. 화면도 간격 동안 카메라를 따라 움직이므로, 나가는 일은 간격 안에서 따집니다.

![그림 9. 간격 중간에 화면을 나가는 초파리](figures/03-fig07-exit.svg)

> 그림 9. 칠한 띠가 간격 동안 카메라를 따라 움직이는 화면이고, 선이 초파리입니다. 초파리가 간격 중간에 띠를 벗어나면, 다음 결정 시각의 state는 $s_{\mathrm{end}}$입니다.

셋을 모아, state $s$에서 action $a$를 유지했을 때 다음 결정 시각에 구역 $F$ 안에 놓일 확률을 $\mathcal P^a(s,F)$로 적습니다. 이것도 action마다 하나씩 있는 kernel입니다. 전제 3과 4에 따라 이 확률은 지금의 state와 action만으로 정해집니다. 같은 $s$에서 `step(a)`를 여러 번 돌리면, 다음 state가 $F$ 안에 든 비율이 이 확률에 가까워집니다.

![그림 10. action을 유지한 한 간격의 전이](figures/03-fig08-transition.svg)

> 그림 10. 결정 시각 $n\Delta$에 state $s$에서 action $a$를 고르고, 다음 결정 시각까지 유지합니다. 그동안 퍼진 운동들 가운데 문 $F$를 지나는 운동들의 확률이 $\mathcal P^a(s,F)$입니다.

## 6. Policy를 정하면

policy로 action을 뽑고, 그 action으로 한 간격을 움직입니다. 그러면 state $s$에서 다음 결정 시각에 $F$ 안에 놓일 확률이 정해지고, 이것을 $\mathcal P^{\pi}(s,F)$로 적습니다. action이 몇 개뿐이면, action마다의 전이 확률을 뽑힐 확률로 평균한 것입니다.

$$\mathcal P^{\pi}(s,F)=\sum_{a}\pi(a\mid s)\,\mathcal P^a(s,F)$$

action이 끊김 없이 이어지면, action의 공간을 아주 작은 구역들로 잘게 나눠 같은 합을 냅니다. 구역을 한없이 잘게 하면 합은 적분이 됩니다.

$$\mathcal P^{\pi}(s,F)=\int_{\mathcal A}\mathcal P^a(s,F)\,\pi(da\mid s)$$

$\pi(da\mid s)$는 고른 action이 $a$ 둘레의 작은 구역에 들 확률입니다.

![그림 11. policy와 전이를 이어 붙이기](figures/03-fig09-policy-then-transition-team.svg)

> 그림 11. state $s$에서 policy가 action을 뽑고, 각 action이 state를 다시 구역 $F$로 보냅니다. 왼쪽 선의 굵기가 뽑힐 확률이고, 두 단계의 확률을 곱해 action에 걸쳐 모은 것이 $\mathcal P^{\pi}(s,F)$입니다.

policy를 정하면 결정 시각의 state들은 02 팀원용의 Markov process가 됩니다. 과거의 event $E$를 거쳐 결정 시각에 $s$에 놓인 운동들을 봅니다. 그 운동들이 다음 결정 시각에 $F$ 안에 놓일 확률은, 과거와 몇 번째 결정인지에 상관없이 $\mathcal P^{\pi}(s,F)$입니다.

$$\boxed{\mathbb P\big[S_{n+1}^{-1}(F)\ \big|\ E\cap S_n^{-1}(\{s\})\big]=\mathcal P^{\pi}(s,F)}$$

수업의 "정책은 MDP를 MP로 만든다"가 이것입니다.

## 7. Reward와 return

policy끼리 어느 것이 나은지 가르려면, agent가 얼마나 잘했는지를 수로 세어야 합니다. 결정 간격마다 받는 수를 reward라 하고, 결정 시각 $n\Delta$부터 다음 결정 시각까지 받는 reward를 $R_{n+1}$로 적습니다. 예를 들어 그 간격 동안 초파리가 화면 안에 있었던 시간을 reward로 셀 수 있습니다. 무엇을 셀지는 목표를 정하는 일이라, 03 문서는 정하지 않고 남깁니다.

03 문서는 reward가 그 간격 동안 일어난 일로만 정해진다고 둡니다. 그러면 전제 3과 4에 따라, 그 평균은 지금의 state와 action만으로 정해집니다. 이것이 수업의 $\mathcal R^a_s$입니다.

초파리를 끝까지 놓치지 않으면 reward는 끝없이 이어집니다. 그래서 $j$걸음 뒤의 reward에는 1보다 작은 $\gamma$를 $j$번 곱해 더하고, 이것을 return이라 합니다.

$$G_n=R_{n+1}+\gamma R_{n+2}+\gamma^2R_{n+3}+\cdots$$

03 문서는 reward의 크기에 한계가 있다고 두므로, 이렇게 모은 합은 유한합니다. 예로 든 reward는 한 간격의 길이를 넘지 않습니다. $\gamma$는 얼마나 먼 reward까지 셀지를 정하는 값입니다.

![그림 12. 간격마다의 reward와 할인한 몫](figures/03-fig10-reward-return.svg)

> 그림 12. 회색 막대가 간격마다 받은 reward이고, 파란 막대가 $\gamma$를 곱해 return에 들어가는 몫입니다. 뒤로 갈수록 몫이 줄고, 초파리가 화면을 나간 점선 뒤로는 reward가 $0$입니다.

이로써 수업의 tuple과 같은 다섯이 모였고, 이 다섯을 묶은 것이 Markov decision process입니다.

$$\langle\mathcal S,\mathcal A,\mathcal P,\mathcal R,\gamma\rangle$$

policy는 이 다섯에 들지 않습니다. 다섯은 agent가 놓인 세계와 목표를 적고, policy는 그 안에서 agent가 고르는 것입니다.

## 8. Value와 Bellman 식

policy $\pi$를 따를 때, state $s$에서 출발한 운동들이 받는 return의 평균을 $v_\pi(s)$라 합니다. $s$에서 action $a$를 고른 운동들의 평균은 $q_\pi(s,a)$입니다. rollout으로 치면, $s$에서 출발한 rollout들의 할인한 합을 평균한 것이 $v_\pi(s)$입니다.

return은 첫 간격의 reward와 그 뒤의 return으로 나뉩니다.

$$G_n=R_{n+1}+\gamma\,G_{n+1}$$

그래서 value도 첫 간격과 그 뒤로 나뉩니다. state와 action이 몇 개뿐이면 수업의 Bellman expectation equation과 같습니다.

$$q_\pi(s,a)=\mathcal R^a_s+\gamma\sum_{s'}\mathcal P^a_{ss'}\,v_\pi(s'),\qquad v_\pi(s)=\sum_{a}\pi(a\mid s)\,q_\pi(s,a)$$

첫 식은 다음 state의 value를 전이의 확률로 평균하고, 둘째 식은 그것을 다시 policy의 확률로 평균합니다. state와 action이 끊김 없이 이어지면, 같은 방식으로 두 합이 적분이 됩니다. 아래 식의 $\mathcal P^a(s,ds')$는 다음 state가 $s'$ 둘레의 작은 구역에 놓일 확률입니다.

$$q_\pi(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}v_\pi(s')\,\mathcal P^a(s,ds'),\qquad v_\pi(s)=\int_{\mathcal A}q_\pi(s,a)\,\pi(da\mid s)$$

![그림 13. Bellman 식의 평균](figures/03-fig11-bellman-team.svg)

> 그림 13. 위의 빈 원이 state $s$, 가운데 점이 policy가 뽑는 action, 아래 빈 원이 다음 state입니다. 아래에서 $v_\pi$를 읽어 전이의 확률로, 다시 policy의 확률로 평균해 올리는 것이 Bellman expectation equation입니다.

## 9. 최적과 value iteration

agent가 찾는 것은 value를 가장 크게 하는 policy입니다. 가장 큰 value를 $v_*$와 $q_*$로 적으면, 수업의 Bellman optimality equation이 섭니다.

$$q_*(s,a)=\mathcal R^a_s+\gamma\sum_{s'}\mathcal P^a_{ss'}\,v_*(s'),\qquad v_*(s)=\max_{a}q_*(s,a)$$

policy로 평균하던 자리에서 가장 좋은 action을 고릅니다. action이 끊김 없이 이어지면 가장 큰 값에 꼭 닿지는 않아서, 03 문서는 max 대신 상한을 씁니다.

이 식의 해는 되풀이로 구합니다. 오른쪽에 value를 넣어 새 value를 얻고, 그것을 다시 오른쪽에 넣습니다. 서로 다른 두 value에서 시작해 이 일을 되풀이하면, 둘 사이의 가장 큰 차이가 매번 $\gamma$배 이하로 줄어듭니다. 그래서 어디서 시작해도 하나의 value로 모이고, 이것이 수업의 value iteration이 모이는 까닭입니다.

![그림 14. 되풀이할 때 줄어드는 차이](figures/03-fig12-contraction.svg)

> 그림 14. 가로가 되풀이한 횟수, 세로가 두 value 사이의 가장 큰 차이입니다. 차이가 매번 $\gamma$배 이하로 줄어 $0$으로 모입니다.

하나의 value로 모인다는 것은 Bellman 식을 정확히 계산할 때의 이야기입니다. 연속 state에서는 value를 표로 적을 수 없어 신경망으로 근사하고, 그때는 모인다는 보장이 없습니다. 학습 방법은 다음 문서에서 다룹니다.

## 10. 기호 모음

| 기호 | 읽는 법 |
|---|---|
| $w$ | 카메라의 각속도 |
| $a$ | action. 카메라의 각가속도 |
| $\Delta$, $n\Delta$ | 결정 간격, $n$번째 결정 시각 |
| $S_n$, $A_n$ | 결정 시각 $n\Delta$의 state와 action |
| $H$ | action의 구역 |
| $\pi(H\mid s)$ | $s$에서 고른 action이 $H$ 안에 들 확률. policy |
| $\mathcal P^a(s,F)$ | $s$에서 $a$를 $\Delta$초 유지했을 때 $F$ 안에 놓일 확률. 전이 |
| $\mathcal P^{\pi}(s,F)$ | policy를 정했을 때의 전이 |
| $\pi(da\mid s)$ | $s$에서 고른 action이 $a$ 둘레의 작은 구역에 들 확률. 적분 안에서 씀 |
| $\mathcal P^a(s,ds')$ | $s$에서 $a$를 $\Delta$초 유지했을 때 다음 state가 $s'$ 둘레의 작은 구역에 놓일 확률. 적분 안에서 씀 |
| $R_{n+1}$ | 결정 시각 $n\Delta$부터 다음 결정 시각까지 받는 reward |
| $\mathcal R^a_s$ | $s$에서 $a$를 골랐을 때 받는 reward의 평균 |
| $\gamma$, $G_n$ | discount, return |
| $v_\pi$, $q_\pi$ | value, action-value |
| $v_*$, $q_*$ | 가장 큰 value와 action-value |
