# 03. 카메라의 결정과 Markov decision process

> [02](../02/02-fly-markov-process.md)의 카메라와 초파리에 카메라를 조종하는 agent를 더해 Markov decision process를 정의합니다.

## 1. 문제 상황

02는 방 안의 카메라와 초파리를 다뤘습니다. 그때 카메라는 물리법칙대로만 돌았고, 무엇을 할지 고르는 쪽은 없었습니다. 이 문서는 카메라를 조종하는 agent를 둡니다. agent가 고르는 것은 카메라의 각가속도이고, 이것을 action이라 부릅니다.

전제는 넷이고, 02의 전제를 다음과 같이 바꿉니다.

1. 한 시각의 상황으로 주어지는 것은 그 시각에 화면에 들어온 공간과 카메라의 각속도, 그리고 그 안에 있는 초파리의 위치와 속도뿐입니다.
2. 상황이 무엇이든, 그 뒤가 어떻게 이어질 수 있는지는 그 상황과 그동안 고른 action만으로 정해집니다. 그 앞이 어땠는지와 그 시각이 언제인지에는 달려 있지 않습니다.
3. 카메라의 회전은 물리법칙만을 따릅니다. 지금 보는 방향과 각속도가 같고 그동안의 각가속도가 같으면, 그 뒤에 보는 방향과 각속도도 같습니다.
4. 초파리의 그 뒤는 여러 가지로 이어질 수 있습니다. 어느 쪽으로 이어지는지의 확률은 지금의 상황과 그동안의 카메라의 움직임만으로 정해지고, 그 앞이 어땠는지와 그 시각이 언제인지에는 달려 있지 않습니다.

넷 모두 살펴 얻은 사실도, 다른 것에서 끌어낸 결과도 아닙니다. agent가 각가속도를 고른다는 것과 함께, 이 문서가 두는 가정입니다. 전제 1에 각속도가 들어간 까닭은 바로 다음 절에서 봅니다.

02처럼 이 문서도 초파리가 화면에 들어와 있는 동안만 다룹니다. 초파리가 화면 밖으로 나간 뒤의 state는 02의 $s_{\mathrm{end}}$입니다.

## 2. State와 action

전제 2는 지금의 상황과 그동안의 action이 그 뒤를 정한다고 말합니다. 상황, 곧 state에 무엇을 담아야 이 말이 성립하는지를 카메라부터 봅니다.

방향만 담으면 성립하지 않습니다. 두 카메라가 같은 방향을 보고 같은 각가속도 $0$을 유지해도, 각속도가 초속 $10^\circ$와 $30^\circ$로 다르면 1초 뒤의 방향은 $20^\circ$ 어긋납니다.

![그림 1. 같은 방향, 다른 각속도](figures/03-fig01-same-direction.svg)

> 그림 1. 두 운동이 같은 방향에서 같은 각가속도 $0$을 유지합니다. 각속도가 달라서 그 뒤에는 서로 다른 방향에 놓입니다.

전제 3에 따르면, 방향과 각속도가 같고 그동안의 각가속도가 같을 때 그 뒤가 같습니다. 그래서 카메라의 state에는 방향과 각속도를 담습니다. 각가속도는 담지 않습니다. 각가속도는 agent가 고르는 action이어서, state와 따로 주어지기 때문입니다.

이것은 01에서 한쪽으로만 도는 카메라가 방향만으로는 그 뒤를 말하지 못한 것, 02에서 초파리의 state에 속도를 넣은 것과 같은 까닭입니다. Markov property가 서는지는 state에 무엇을 담느냐에 달려 있습니다.

초파리는 02의 state를 그대로 씁니다. 전제 4에 따라 초파리의 그 뒤는 지금의 위치와 속도에 기댑니다. 초파리가 속도를 바꾸는 때가 지금까지 곧게 난 시간에 달린다면 이 가정은 깨지고, 그때는 그 시간도 state에 넣어야 합니다.

**Notation.** 카메라의 각속도를

$$w=(w_{\mathrm{yaw}},\,w_{\mathrm{pitch}})$$

로 적습니다. 방향 $s_{\mathrm{cam}}$, 초파리의 위치와 속도의 쌍 $s_{\mathrm{fly}}$, 초파리가 화면 밖으로 나간 뒤의 state $s_{\mathrm{end}}$는 02의 것입니다.

**Definition 1 — State, state space**

방향과 각속도와 초파리의 위치와 속도를 묶은 $(s_{\mathrm{cam}},w,s_{\mathrm{fly}})$, 그리고 $s_{\mathrm{end}}$를 state라 합니다. 가능한 state 전체의 집합

$$\boxed{\mathcal S=\{(s_{\mathrm{cam}},w,s_{\mathrm{fly}}):\ s_{\mathrm{fly}}\text{의 위치가 }\mathrm{View}(s_{\mathrm{cam}})\text{ 안에 있다}\}\cup\{s_{\mathrm{end}}\}}$$

를 state space라 합니다. state는 $s$, $s'$으로 적습니다.

이 $\mathcal S$는 02의 state space에 각속도를 더한 것입니다. 02의 kernel과 Markov process의 정의, 확률을 이어 붙인 정리는 state space가 무엇이든 그대로 읽히므로, 이 $\mathcal S$ 위에서도 그대로 씁니다.

**Definition 2 — Action, action space**

agent가 고르는 각가속도

$$a=(a_{\mathrm{yaw}},\,a_{\mathrm{pitch}})$$

를 action이라 하고, 고를 수 있는 action 전체의 집합 $\mathcal A$를 action space라 합니다.

$\mathcal A$의 범위와, 각속도에 한계를 둘지는 문제 상황이 정하지 않습니다. 이 문서는 두 범위가 끊김 없이 이어진 값이라는 것만 씁니다.

## 3. 결정 시각

agent는 지금의 state를 보고 action을 고른다고 둡니다. 앞의 전제들은 state에서 action을 고르는 규칙이 어떤 꼴인지는 정하지 않습니다. 같은 state에서 늘 같은 action을 고를 수도 있고, action을 확률로 뽑을 수도 있습니다. 확률로 뽑는 규칙을 쓰는 까닭은 학습 중의 탐색에 있고, 이것은 학습 방법을 다루는 문서에서 다룹니다.

두 경우를 차례로 봅니다. 먼저 확률로 뽑는 경우입니다. 이렇게 뽑은 action은 지금의 state에만 기대므로, state가 같으면 서로 다른 시각에 뽑은 action끼리는 상관이 없습니다. 이 뽑기를 연속 시간의 모든 시각에서 한다고 해 봅니다.

시간 간격을 하나 잡아 그 길이를 $\Delta$로 적고, 이 간격을 $m$개의 조각으로 나눠 조각마다 새로 뽑는 경우부터 봅니다. 짧은 간격 안에서는 state가 거의 같으므로, 각속도에 쌓이는 변화는 같은 분포에서 따로 뽑은 값들의 평균에 가깝습니다.

$$\frac{\Delta}{m}\sum_{j=1}^{m}A_j\ \longrightarrow\ \Delta\,\mathbb E[A]\qquad(m\to\infty)$$

$A_j$는 $j$번째 조각에서 뽑은 action이고, $\mathbb E[A]$는 그 규칙이 뽑는 action의 평균입니다. 이 평균의 variance는 $1/m$에 비례해 줄어듭니다. 그래서 모든 시각에서 뽑으면 카메라에 남는 것은 action의 평균뿐이고, 뽑기의 확률은 아무 일도 하지 않습니다.

![그림 2. 잘게 나눌수록 평균으로 모이는 운동](figures/03-fig02-averaging.svg)

> 그림 2. 회색 선 하나가 운동 하나에서 쌓인 각속도의 변화이고, 파란 선이 평균입니다. 조각을 잘게 나눌수록 운동들이 평균으로 모입니다.

늘 같은 action을 고르는 경우에도 문제가 남습니다. 고르는 action이 state에 따라 끊어지며 바뀌면, 그 규칙을 매 순간 따르는 운동이 없을 수 있습니다.

예를 들어 yaw의 각속도를 보고 각가속도를 고르는 규칙을 봅니다. 각속도가 양수이면 줄이는 쪽으로, $0$ 이하이면 늘리는 쪽으로 같은 크기의 각가속도를 고릅니다.

각속도가 $0$이면 규칙은 늘리는 쪽을 고르므로, 각속도는 $0$에 머물 수도 $0$ 아래로 내려갈 수도 없습니다. 그런데 양수가 되면 규칙은 줄이는 쪽을 고르므로, 양수로 올라갈 수도 없습니다. 그래서 각속도가 $0$인 순간부터 이 규칙을 매 순간 따르는 운동은 없습니다.

![그림 3. 끊어지며 바뀌는 규칙](figures/03-fig14-switching-rule.svg)

> 그림 3. 가로는 시간, 세로는 yaw의 각속도입니다. 각속도가 $0$ 위에 있으면 규칙이 아래로, $0$이거나 그 아래에 있으면 위로 밀어서, $0$에서 출발해 이 규칙을 매 순간 따르는 곡선은 없습니다.

고르는 action이 state에 따라 매끄럽게 바뀌면 이런 일은 생기지 않고, 매 순간 따르는 운동이 정해집니다. 그러나 앞의 전제들은 규칙이 그렇다고 정하지 않습니다.

그러므로 어떤 규칙이든 그 규칙대로 운동이 정해지게 하려면, 결정은 서로 떨어진 시각에서만 하고 그 사이에는 고른 action을 유지해야 합니다. 이것이 시간을 쪼개게 되는 원인입니다.

이 논증이 정하는 것은 결정 시각이 띄엄띄엄 놓인다는 것까지입니다. 간격을 일정하게 둘지와 얼마로 둘지는 정해지지 않고 남는 선택이고, 이 문서는 일정한 간격을 둡니다.

**Notation.** 결정과 결정 사이의 시간을 결정 간격이라 하고 $\Delta$로 적습니다. $n$번째 결정 시각은 $n\Delta$이고, 그때의 state와 action을 $S_n$, $A_n$으로 적습니다.

여기서부터 $\Omega$의 원소 하나는 카메라와 초파리의 운동과, 그 운동에서 agent가 고른 action을 함께 담습니다. $S_n$은 01의 $S_t$에서 시각을 $n\Delta$로 둔 것이고, $\mathcal S$의 event $F$에 $\Omega$의 event $S_n^{-1}(F)$를 대응시킵니다. $A_n$도 같은 꼴로, $\mathcal A$의 event $H$에 $\Omega$의 event $A_n^{-1}(H)$를 대응시킵니다.

![그림 4. 결정 시각과 유지되는 action](figures/03-fig03-decision-times.svg)

> 그림 4. 세로 점선이 결정 시각이고, 위의 계단이 그때 고른 action, 아래의 곡선이 state입니다. action은 결정 시각에만 바뀌고, state는 그 사이에도 끊김 없이 움직입니다.

시간은 이렇게 쪼개도 되지만, state는 그렇지 않습니다. 둘의 차이는 쪼개면서 무엇을 버리느냐에 있습니다.

시간을 쪼개면 버리는 것이 없습니다. 결정 사이에 agent는 실제로 action을 유지하고, 그 사이에 일어나는 일은 02의 kernel이 모두 담습니다. 그래서 결정 시각만 골라 보아도 전제 2부터 4가 말하는 성질이 그대로 남습니다.

state를 칸으로 쪼개면, 한 칸 안에 그 뒤가 서로 다른 state들이 섞입니다. 같은 칸 안에서도 각속도가 다르면 다음 결정 시각에 닿는 칸이 다르므로, 칸만 알아서는 다음 칸의 확률이 정해지지 않습니다.

![그림 5. 시간을 쪼갤 때와 state를 쪼갤 때](figures/03-fig04-time-vs-state-split.svg)

> 그림 5. 왼쪽은 시간을 쪼갠 것이고, 결정 시각마다 state가 하나씩 놓입니다. 오른쪽은 state를 칸으로 쪼갠 것이고, 같은 칸 안의 두 state가 다음 결정 시각에 서로 다른 칸으로 갑니다.

칸으로 쪼갠 것이 어떤 출발에서나 Markov가 되는 것은, 한 칸 안의 모든 state가 다른 칸마다 같은 확률로 넘어갈 때뿐입니다. 이 조건을 lumpability라 하고, 카메라의 회전과 초파리의 운동에서는 이 조건이 서지 않습니다. 그래서 state를 쪼개는 것은 세계를 근사하는 일이 되고, 칸의 크기에 따라 문제가 바뀝니다.

정리하면, 시간을 쪼개는 것은 agent가 결정하는 방식을 옮겨 적는 일이고 state를 쪼개는 것은 세계의 정보를 버리는 일입니다.

## 4. Policy

이제 결정 시각마다 action을 뽑는 규칙을 적습니다. 이 규칙은 state와 action을 잇고, 둘은 서로 다른 공간 $\mathcal S$와 $\mathcal A$에 값을 갖습니다.

action은 끊김 없이 이어진 값이라, action 하나가 뽑힐 확률은 $0$일 수 있습니다. 반대로 늘 같은 action을 고르는 규칙은 action 하나에 확률 $1$을 줍니다. 02에서도 state 하나에 확률이 모이는 경우와 구역에 퍼지는 경우를 함께 적어야 했습니다. 그래서 여기서도 확률은 action의 구역에 얹습니다.

반면 앞자리는 state 하나로 둡니다. 앞자리의 $s$는 이미 놓인 상황이고, 그 상황을 지나는 운동 전체를 보는 자리이기 때문입니다.

**Notation.** 결정 시각 $n\Delta$의 action을 고르기 전까지의 state와 action에 관한 event를 $E$로 적습니다. 01의 $E$에 action을 더한 것입니다.

**Definition 3 — Policy**

state $s$와 $\mathcal A$의 event $H$마다 $0$과 $1$ 사이의 수 $\pi(H\mid s)$를 하나씩 주되, 서로 겹치지 않는 event $H_1,H_2,\dots$에서

$$\pi(\mathcal A\mid s)=1,\qquad \pi\Big(\bigcup_i H_i\ \Big|\ s\Big)=\sum_i\pi(H_i\mid s)$$

를 만족하고, 결정 시각마다 $E$가 $S_n^{-1}(\{s\})$와 겹치면

$$\boxed{\mathbb P\big[A_n^{-1}(H)\ \big|\ E\cap S_n^{-1}(\{s\})\big]=\pi(H\mid s)}$$

가 성립하는 것을 policy라 합니다.

결정 시각 $n\Delta$에 state가 $s$인 운동들 가운데, 고른 action이 구역 $H$ 안에 있는 운동들의 확률입니다. 그 값이 과거 $E$와 $n$에 상관없이 $\pi(H\mid s)$라는 것이 이 정의의 뜻입니다. 앞자리는 state 하나이고, 뒷자리는 action의 구역입니다.

![그림 6. state 하나에서 action의 구역으로](figures/03-fig05-policy.svg)

> 그림 6. 왼쪽 세로선이 state의 공간, 오른쪽 세로선이 action의 공간입니다. state $s$에서 뽑힌 action 가운데 구역 $H$에 드는 것들의 확률이 $\pi(H\mid s)$입니다.

이 꼴은 서로 다른 두 공간을 잇는 kernel입니다. 앞 공간의 점 하나마다 뒤 공간 위의 확률을 하나씩 줍니다. 02의 kernel도 같은 꼴이고, 앞뒤가 모두 $\mathcal S$였을 뿐입니다.

이 정의와 뒤의 정의들에서 조건으로 건 event의 확률은 $0$일 수 있습니다. 그때의 조건부 확률은 02에서처럼 확률론 교과서의 정의를 빌려 읽습니다.

## 5. 전이

이제 state $s$에서 action $a$를 골라 다음 결정 시각까지 유지했을 때, 그때의 state가 어디에 놓이는지를 봅니다. 카메라, 초파리, 화면을 나가는 일의 셋으로 나뉩니다.

카메라는 전제 3을 따릅니다. 각가속도가 간격 동안 일정하므로, yaw와 pitch마다 다음 결정 시각의 각속도 $w'$과 방향 $s'_{\mathrm{cam}}$은 다음과 같습니다.

$$w'=w+a\,\Delta,\qquad s'_{\mathrm{cam}}=s_{\mathrm{cam}}+w\,\Delta+\tfrac12\,a\,\Delta^2$$

각속도에는 각가속도가 간격만큼 쌓이고, 방향에는 처음의 각속도와 쌓인 각가속도가 함께 더해집니다. yaw는 $360^\circ$를 넘으면 되돌아오는 값으로 읽습니다.

pitch는 한계 안에서만 움직이므로 규칙이 하나 더 필요합니다. 이 문서는 pitch가 한계에 닿는 순간 바깥쪽 각속도를 $0$으로 하고, 그 뒤로는 한계를 넘지 않게 둡니다. 문제 상황은 이 규칙을 정하지 않으므로, 이것은 이 문서의 선택입니다.

![그림 7. 한 간격 동안의 yaw와 pitch](figures/03-fig06-yaw-pitch.svg)

> 그림 7. 가로가 한 간격이고, 왼쪽이 yaw, 오른쪽이 pitch입니다. 각가속도를 유지하면 방향은 매끄럽게 휘고, pitch는 한계에 닿은 뒤 그 높이에 머뭅니다.

초파리는 전제 4를 따릅니다. 02의 Example 2처럼 곧게 날다가 기억 없이 속도를 새로 뽑는다면, 한 간격 동안 한 번도 새로 뽑지 않을 확률은 $e^{-k\Delta}$이고 나머지 확률은 구역에 퍼집니다. 초파리가 카메라의 움직임에 반응한다고 두어도 됩니다. 간격 동안의 카메라의 움직임은 지금의 state와 action으로 정해지기 때문입니다.

화면을 나가는 일은 간격 안에서 따져야 합니다. 화면은 간격 동안 카메라를 따라 움직이고, 초파리도 그동안 움직입니다. 초파리가 화면을 벗어나는 순간이 간격 안에 있으면 다음 결정 시각의 state는 $s_{\mathrm{end}}$이고, $s_{\mathrm{end}}$에서는 어떤 action을 골라도 $s_{\mathrm{end}}$에 머뭅니다.

![그림 8. 간격 중간에 화면을 나가는 초파리](figures/03-fig07-exit.svg)

> 그림 8. 칠한 띠가 간격 동안 카메라를 따라 움직이는 화면이고, 선이 초파리입니다. 초파리가 간격 중간에 띠를 벗어나면, 다음 결정 시각의 state는 $s_{\mathrm{end}}$입니다.

셋을 모으면 다음 결정 시각의 state가 어디에 놓일 확률이 정해집니다. 카메라 쪽은 한 점으로 정해지고, 초파리 쪽은 구역에 퍼지며, 일부 확률은 $s_{\mathrm{end}}$에 놓입니다. 한 점에 모이는 몫과 구역에 퍼지는 몫이 함께 있으므로, 02에서처럼 수를 event에 얹습니다.

이 확률은 각가속도를 $a$로 유지한 세계를 02처럼 연속 시간으로 적은 kernel에서, 한 간격이 지난 값입니다. 전제 3과 4에 따라 이 확률은 지금의 state와 action, 그리고 도착할 구역만으로 정해지고, 과거와 결정 시각에는 달려 있지 않습니다.

**Definition 4 — 전이**

state $s$, action $a$, $\mathcal S$의 event $F$마다 $0$과 $1$ 사이의 수 $\mathcal P^a(s,F)$를 하나씩 둡니다. 이 수가 $a$마다 02의 kernel의 두 조건을 만족하고, 결정 시각마다 $E$와 $S_n^{-1}(\{s\})$와 $A_n^{-1}(\{a\})$가 함께 겹칠 때

$$\boxed{\mathbb P\big[S_{n+1}^{-1}(F)\ \big|\ E\cap S_n^{-1}(\{s\})\cap A_n^{-1}(\{a\})\big]=\mathcal P^a(s,F)}$$

가 성립하면, 이것을 전이라 합니다.

결정 시각에 state $s$에서 action $a$를 고른 운동들 가운데, 다음 결정 시각에 구역 $F$ 안에 놓이는 운동들의 확률입니다. 식의 오른쪽에 과거 $E$와 $n$이 남지 않는다는 것이 결정 시각에서의 Markov property입니다.

![그림 9. action을 유지한 한 간격의 전이](figures/03-fig08-transition.svg)

> 그림 9. 결정 시각 $n\Delta$에 state $s$에서 action $a$를 고르고, 다음 결정 시각까지 유지합니다. 그동안 퍼진 운동들 가운데 문 $F$를 지나는 운동들의 확률이 $\mathcal P^a(s,F)$입니다.

## 6. Policy를 정하면

이제 policy와 전이를 이어 붙입니다. state $s$에서 policy로 action을 뽑고, 그 action으로 한 간격을 움직입니다. action마다의 전이 확률을 뽑힐 확률로 평균하면, state $s$에서 $F$로 갈 확률이 됩니다.

**Notation.** $a$마다 값이 정해진 수를 $\pi(\cdot\mid s)$가 주는 확률로 평균한 것을 적분 $\int_{\mathcal A}\cdots\,\pi(da\mid s)$로 적습니다. $\pi(da\mid s)$는 action이 $a$ 둘레의 작은 구역에 뽑힐 확률입니다. $\mathcal P^a(s,ds')$도 같은 뜻으로 씁니다. 이 적분은 02에서처럼 확률론 교과서의 정의를 빌린 것입니다.

$$\mathcal P^{\pi}(s,F)=\int_{\mathcal A}\mathcal P^a(s,F)\,\pi(da\mid s)$$

결정 시각에 $s$에 있을 때, policy가 뽑은 action으로 한 간격을 움직여 다음 결정 시각에 $F$ 안에 놓일 확률입니다.

![그림 10. policy와 전이를 이어 붙이기](figures/03-fig09-policy-then-transition.svg)

> 그림 10. state $s$에서 policy가 action을 뽑고, 각 action이 state를 다시 구역 $F$로 보냅니다. 왼쪽 선의 굵기가 뽑힐 확률이고, 두 단계의 확률을 곱해 action에 걸쳐 모은 것이 $\mathcal P^{\pi}(s,F)$입니다.

과거 $E$를 거쳐 $s$에 놓인 운동들을, 결정 시각 $n\Delta$에 고른 action으로 나눠 봅니다. action이 구역 $H$에 들 확률은 Definition 3에 따라 $\pi(H\mid s)$이고, action이 $a$일 때 $F$로 갈 확률은 Definition 4에 따라 $\mathcal P^a(s,F)$입니다. 둘 다 과거 $E$와 $n$에 달려 있지 않으므로, 둘을 모은 값도 그렇습니다.

**Theorem 1**

policy $\pi$와 전이 $\mathcal P^a$가 있으면, 결정 시각마다 $E$가 $S_n^{-1}(\{s\})$와 겹칠 때 다음이 성립합니다.

$$\boxed{\mathbb P\big[S_{n+1}^{-1}(F)\ \big|\ E\cap S_n^{-1}(\{s\})\big]=\mathcal P^{\pi}(s,F)}$$

policy를 정하면 결정 시각의 state들은 02의 Markov process가 됩니다. 02의 Markov process의 정의에서 시각 $t$와 $u$를 결정 시각 $n\Delta$와 간격 $\Delta$로 바꾼 것입니다. 그래서 02에서 확률을 이어 붙인 정리도 간격의 배수마다 그대로 씁니다.

## 7. Reward와 return

policy는 여럿일 수 있습니다. 그 가운데 어느 것이 나은지를 가르려면, agent가 얼마나 잘했는지를 수로 세어야 합니다. 이 문서는 결정 간격마다 수를 하나 받고, 받은 수를 모아 견준다고 둡니다. 그 수를 reward라 하고, 결정 시각 $n\Delta$부터 다음 결정 시각까지 받는 reward를 $R_{n+1}$로 적습니다.

reward의 값은 문제 상황이 정하지 않습니다. reward를 정하는 일은 무엇을 잘했다고 셀지, 곧 목표를 정하는 일입니다. 예를 들어 초파리가 화면 안에 있었던 시간을 세기로 하면, $R_{n+1}$은 그 간격 동안 초파리가 화면 안에 있었던 시간입니다.

이 예처럼 reward는 그 간격 동안 일어난 일로만 정해진다고 둡니다. 그러면 전제 3과 4에 따라, 결정 시각에 state $s$에서 action $a$를 고른 운동들이 받는 reward의 평균은 과거와 $n$에 달려 있지 않습니다. 곧 $E$와 $S_n^{-1}(\{s\})$와 $A_n^{-1}(\{a\})$가 함께 겹칠 때 다음과 같습니다.

$$\mathcal R^a_s=\mathbb E\big[R_{n+1}\ \big|\ E\cap S_n^{-1}(\{s\})\cap A_n^{-1}(\{a\})\big]$$

이제 받은 reward를 모읍니다. 초파리가 화면을 나가면 state는 $s_{\mathrm{end}}$에 머물고, 그 뒤의 reward는 $0$으로 둡니다. 그래서 초파리를 놓치면 합은 거기서 끝납니다.

그런데 초파리를 끝까지 놓치지 않으면 reward를 받는 일이 끝나지 않습니다. 그때 reward를 그대로 더한 합은 끝없이 커질 수 있고, 그러면 합으로 policy끼리 견줄 수 없습니다. 그래서 $j$걸음 뒤의 reward에는 1보다 작은 $\gamma$를 $j$번 곱해 더합니다. 합을 유한하게 하는 방법이 이것만은 아니고, 이 문서는 이 방법을 고릅니다.

할인해 모은 합이 늘 유한하도록, 이 문서는 reward의 크기가 $R_{\max}$를 넘지 않는다고 둡니다. 앞의 예라면 reward는 한 간격의 길이 $\Delta$를 넘지 않습니다. 그러면 이렇게 모은 합은 다음을 넘지 않습니다.

$$\Big|\sum_{j=0}^{\infty}\gamma^jR_{n+j+1}\Big|\le\sum_{j=0}^{\infty}\gamma^jR_{\max}=\frac{R_{\max}}{1-\gamma}$$

**Definition 5 — Reward function, return**

위의 $\mathcal R^a_s$를 reward function이라 합니다. 결정 시각 $n\Delta$ 뒤로 받는 reward를 할인해 모은

$$\boxed{G_n=\sum_{j=0}^{\infty}\gamma^jR_{n+j+1}=R_{n+1}+\gamma R_{n+2}+\gamma^2R_{n+3}+\cdots}$$

를 return이라 하고, $\gamma$를 discount라 합니다.

![그림 11. 간격마다의 reward와 할인한 몫](figures/03-fig10-reward-return.svg)

> 그림 11. 회색 막대가 간격마다 받은 reward이고, 파란 막대가 $\gamma$를 곱해 return에 들어가는 몫입니다. 뒤로 갈수록 몫이 줄고, 초파리가 화면을 나간 점선 뒤로는 reward가 $0$입니다.

$\gamma$의 값은 정해지지 않고 남습니다. 얼마나 먼 reward까지 셀지를 정하는 선택이고, 대략 $1/(1-\gamma)$걸음 앞까지를 봅니다.

이로써 Markov decision process를 이루는 다섯이 모였습니다.

**Definition 6 — Markov decision process**

state space $\mathcal S$, action space $\mathcal A$, 전이 $\mathcal P^a$, reward function $\mathcal R^a_s$, $0$ 이상이고 1보다 작은 discount $\gamma$를 묶은

$$\boxed{\langle\mathcal S,\mathcal A,\mathcal P,\mathcal R,\gamma\rangle}$$

를 Markov decision process라 합니다.

policy는 Definition 6의 다섯에 들지 않습니다. 다섯은 agent가 놓인 세계와 목표를 적고, policy는 그 안에서 agent가 고르는 것입니다.

## 8. Value와 Bellman 식

Theorem 1에 따라 policy를 정하면 결정 시각의 state는 Markov process가 되고, reward의 평균도 $n$에 달려 있지 않습니다. 그래서 같은 state에서 출발한 운동들의 return의 평균은, 출발한 결정 시각과 상관없이 정해집니다.

**Definition 7 — Value, action-value**

policy $\pi$를 따를 때

$$v_\pi(s)=\mathbb E\big[G_n\ \big|\ S_n^{-1}(\{s\})\big],\qquad q_\pi(s,a)=\mathbb E\big[G_n\ \big|\ S_n^{-1}(\{s\})\cap A_n^{-1}(\{a\})\big]$$

를 state $s$의 value와, state $s$와 action $a$의 action-value라 합니다.

$v_\pi(s)$는 결정 시각에 $s$에 있는 운동들이 그 뒤로 받는 return의 평균이고, $q_\pi(s,a)$는 그 가운데 $a$를 고른 운동들의 평균입니다. 앞자리가 state 하나, 또는 state와 action 하나씩인 것은 앞의 kernel들과 같습니다.

Bellman 식은 return을 둘로 나누는 데서 나옵니다. 첫 간격의 reward와, 그 뒤의 return입니다.

$$G_n=R_{n+1}+\gamma\,G_{n+1}$$

state $s$에서 action $a$를 고른 운동들의 평균을 잡습니다. 첫 항의 평균은 $\mathcal R^a_s$입니다. 둘째 항은 다음 결정 시각의 state $s'$에 따라 나눕니다.

다음 state가 $s'$이면, Theorem 1과 reward의 가정에 따라 그 뒤의 return의 평균은 지나온 $s$와 $a$에 상관없이 $v_\pi(s')$입니다. 이것을 전이의 확률로 평균하면 $q_\pi$가 나옵니다. 또 state $s$에서 출발하면 action은 policy가 뽑으므로, $v_\pi$는 $q_\pi$를 policy로 평균한 것입니다.

**Theorem 2**

policy $\pi$를 따를 때 다음이 성립합니다.

$$\boxed{q_\pi(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}v_\pi(s')\,\mathcal P^a(s,ds'),\qquad v_\pi(s)=\int_{\mathcal A}q_\pi(s,a)\,\pi(da\mid s)}$$

이것을 Bellman expectation equation이라 합니다.

$s_{\mathrm{end}}$에서는 그 뒤의 reward가 모두 $0$이므로 value도 $0$입니다.

![그림 12. Bellman 식의 평균](figures/03-fig11-bellman.svg)

> 그림 12. 위의 빈 원이 state $s$, 가운데 점이 policy가 뽑는 action, 아래 빈 원이 다음 state입니다. 아래에서 $v_\pi$를 읽어 전이의 확률로, 다시 policy의 확률로 평균해 올리는 것이 Theorem 2입니다.

## 9. 최적과 수렴

agent가 찾는 것은 value를 가장 크게 하는 policy입니다. 그래서 모든 policy에 걸친 value의 상한을 둡니다.

**Definition 8 — Optimal value**

$$v_*(s)=\sup_\pi v_\pi(s),\qquad q_*(s,a)=\sup_\pi q_\pi(s,a)$$

를 optimal value와 optimal action-value라 합니다.

policy와 action은 끊김 없이 이어진 범위에서 고르므로, 가장 큰 값에 실제로 닿는다는 보장이 없습니다. 그래서 max 대신 sup으로 적습니다. 최적일 때는 action을 policy로 평균하지 않고 가장 좋은 쪽을 고르므로, Theorem 2의 평균 자리에 sup이 들어갑니다.

**Theorem 3**

$$\boxed{q_*(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}v_*(s')\,\mathcal P^a(s,ds'),\qquad v_*(s)=\sup_{a\in\mathcal A}q_*(s,a)}$$

이것을 Bellman optimality equation이라 합니다. 연속 공간에서 이 식이 성립하려면 측도론의 조건이 몇 가지 필요하고, 그 조건과 증명은 교과서에서 빌려 옵니다. 그래서 Theorem 3은 이 문서가 전개해 얻은 것이 아니라 빌려 온 결과입니다.

이 식의 해는 되풀이로 구할 수 있습니다. Theorem 3의 두 식을 하나로 묶으면, 오른쪽에 value 하나를 넣어 새 value를 얻는 연산이 됩니다. 이 연산을 Bellman 연산이라 하고 $\mathcal T$로 적습니다.

$$\mathcal T v(s)=\sup_{a\in\mathcal A}\Big(\mathcal R^a_s+\gamma\int_{\mathcal S}v(s')\,\mathcal P^a(s,ds')\Big)$$

Theorem 2의 두 식을 묶은 연산도 같은 꼴이고, sup 자리에 policy로 평균한 값이 들어갑니다. 아래의 성질은 두 연산에서 모두 성립합니다.

두 value $v_1$, $v_2$에 이 연산을 한 번 하면, 둘의 차이는 $\gamma$를 곱한 뒤 확률로 평균됩니다. 확률로 평균한 차이는 가장 큰 차이를 넘지 않고, sup끼리의 차이도 가장 큰 차이를 넘지 않습니다.

**Theorem 4**

$\gamma$가 1보다 작으면, 크기에 한계가 있는 두 value $v_1$, $v_2$에서 다음이 성립합니다.

$$\boxed{\sup_s\big|\mathcal T v_1(s)-\mathcal T v_2(s)\big|\le\gamma\,\sup_s\big|v_1(s)-v_2(s)\big|}$$

연산을 한 번 할 때마다 두 value의 가장 큰 차이가 $\gamma$배 이하로 줄어듭니다.

![그림 13. 되풀이할 때 줄어드는 차이](figures/03-fig12-contraction.svg)

> 그림 13. 가로가 연산을 되풀이한 횟수, 세로가 두 value 사이의 가장 큰 차이입니다. 차이가 매번 $\gamma$배 이하로 줄어 $0$으로 모입니다.

이렇게 매번 일정한 비율로 차이를 줄이는 연산은, 어디서 시작해도 되풀이한 값들이 하나의 value로 모입니다. 그 value가 Bellman 식의 해이고 하나뿐이라는 것이 Banach의 고정점 정리이며, 이 정리도 빌려 옵니다. reward의 크기가 $R_{\max}$를 넘지 않으므로, $\mathcal T$는 크기에 한계가 있는 value를 다시 그런 value로 보냅니다. 그래서 이 정리를 쓸 수 있고, 이렇게 되풀이해 value를 구하는 방법을 value iteration이라 합니다.

이 보장은 Bellman 식을 정확히 계산할 때의 것입니다. 연속 state에서는 value를 표로 적을 수 없어 신경망으로 근사하고, 그때는 되풀이한 값들이 모인다는 보장이 없습니다. 그 문제는 학습 방법을 다루는 문서로 미룹니다.

## 10. 교재와의 대응

교재는 Markov decision process를 tuple $\langle\mathcal S,\mathcal A,\mathcal P,\mathcal R,\gamma\rangle$로 적습니다. 이 문서와는 다음과 같이 대응합니다. 수업의 자리는 Lecture 02와 03의 쪽으로 적었습니다.

| 교재 | 이 문서 |
|---|---|
| state의 finite 집합 $\mathcal S$ | 방향, 각속도, 초파리의 위치와 속도를 묶은 것과 $s_{\mathrm{end}}$의 집합 $\mathcal S$ |
| action의 finite 집합 $\mathcal A$ | 각가속도의 집합 $\mathcal A$ |
| 시각 $t$ | 결정 시각 $n\Delta$ |
| $\pi(a\mid s)$, Lecture 02의 8쪽 | $\pi(H\mid s)$, Definition 3 |
| $\mathcal P^a_{ss'}$ | $\mathcal P^a(s,F)$, Definition 4 |
| $\mathcal P^{\pi}_{ss'}$, Lecture 02의 41쪽 | $\mathcal P^{\pi}(s,F)$ |
| 정책은 MDP를 MP로 만든다, Lecture 02의 41쪽 | Theorem 1 |
| reward 합의 기대값을 최대화하는 목표, Lecture 02의 5쪽 | reward와 return, Definition 5 |
| $\mathcal R^a_s$ | $\mathcal R^a_s$ |
| $G_t$ | $G_n$ |
| tuple, Lecture 02의 39쪽 | Definition 6 |
| $v_\pi$와 $q_\pi$, Lecture 02의 42쪽 | Definition 7 |
| Bellman expectation equation, Lecture 02의 43쪽 | Theorem 2 |
| $v_*$와 $q_*$, Lecture 03의 14쪽 | Definition 8 |
| Bellman optimality equation | Theorem 3 |
| value iteration의 수렴, Lecture 03의 13쪽 | Theorem 4 |
| state와 action에 걸친 합 | 적분 |
| max | sup |

수업의 식은 이 문서의 식에서 구역을 점 하나로, 적분을 합으로, sup을 max로 바꾼 것입니다. 예를 들어 action이 몇 개뿐이면, 구역의 확률은 그 안의 action마다의 확률을 더한 것입니다.

$$\pi(H\mid s)=\sum_{a\in H}\pi(a\mid s)$$

![그림 14. 유향그래프와 kernel](figures/03-fig13-graph-and-kernel.svg)

> 그림 14. 왼쪽은 교재의 유향그래프이고, state에서 action을 거쳐 다음 state로 가는 간선마다 수가 붙습니다. 오른쪽은 이 문서이고, state 하나에서 action의 구역과 다음 state의 구역에 수가 붙습니다.

Theorem 2의 적분을 합으로 바꾸면 수업의 Bellman expectation equation이 됩니다.

$$q_\pi(s,a)=\mathcal R^a_s+\gamma\sum_{s'\in\mathcal S}\mathcal P^a_{ss'}\,v_\pi(s'),\qquad v_\pi(s)=\sum_{a\in\mathcal A}\pi(a\mid s)\,q_\pi(s,a)$$

결정 시각에 0, 1, 2, …로 번호를 붙이면 시각도 수업과 같아집니다.

Definition 6은 수업의 tuple과 같은 꼴이고, 다른 것은 둘입니다. $\mathcal S$와 $\mathcal A$가 끊김 없이 이어진 집합이라는 것과, reward를 받는 일이 끝나지 않을 수 있어 $\gamma$를 1보다 작게 둔다는 것입니다.

## 11. 정리

| 개념 | 원인 | 성격 |
|---|---|---|
| agent가 각가속도를 고름 | 문제 상황 | 가정 |
| 전제 1부터 4 | 문제 상황 | 가정 |
| state에 각속도를 담음 | 전제 2를 두려면 필요함. 전제 3과 그림 1의 반례 | 도출 |
| State space $\mathcal S$ | 전제 1 | definition |
| Action space $\mathcal A$ | agent가 고르는 것 | definition |
| agent가 지금의 state를 보고 action을 고름 | 문제 상황이 정하지 않음 | 가정 |
| action을 고르는 규칙의 꼴을 정하지 않음 | 전제가 정하지 않음 | 선택 |
| 결정이 띄엄띄엄 놓임 | 매 순간 확률로 뽑으면 평균만 남고, 끊어지며 바뀌는 규칙은 따르는 운동이 없을 수 있음 | 도출 |
| 결정 간격을 일정하게 둠 | 문제 상황이 정하지 않음 | 선택 |
| state를 쪼개지 않음 | lumpability가 서지 않음 | 도출 |
| Policy $\pi(H\mid s)$ | action 하나의 확률이 $0$일 수 있음 | definition |
| pitch의 한계에서의 규칙 | 문제 상황이 정하지 않음 | 선택 |
| 전이 $\mathcal P^a(s,F)$ | 전제 3과 4 | definition |
| policy를 정하면 Markov process가 됨 | Definition 3과 4 | 도출 |
| reward를 간격마다 받아 모아 견줌 | policy끼리 견줄 수가 필요함 | 선택 |
| reward가 그 간격의 일로만 정해짐 | 문제 상황이 정하지 않음 | 선택 |
| Reward function | 위의 두 선택과 전제 3, 4 | definition |
| reward가 세는 목표 | 문제 상황이 정하지 않음 | 선택 |
| 할인해서 모음 | 합이 유한해야 하는데 reward를 받는 일이 끝나지 않을 수 있음 | 선택 |
| reward의 크기에 한계 $R_{\max}$를 둠 | 합이 늘 유한해야 함 | 선택 |
| $\gamma$의 값 | 문제 상황이 정하지 않음 | 선택 |
| Markov decision process | 위의 다섯 | definition |
| Value와 action-value | Theorem 1과 reward function | definition |
| Bellman expectation equation | return을 나눔과 Theorem 1 | 도출 |
| Bellman optimality equation | 측도론의 조건 | 빌림 |
| Bellman 연산의 수축 | 확률의 평균 | 도출 |
| value iteration의 수렴 | Banach의 고정점 정리 | 빌림 |

정해지지 않고 남는 것은 일곱입니다. 이 문서는 값을 정하지 않고, 무엇을 고르는 선택인지만 밝힙니다.

- 결정 간격 $\Delta$의 값
- action space $\mathcal A$의 범위
- 각속도에 한계를 둘지와 그 값
- pitch의 한계에서의 규칙. 이 문서는 바깥쪽 각속도를 $0$으로 하는 규칙을 골랐습니다.
- 초파리의 성질. 속도를 새로 뽑는 빠르기 $k$와 새 속도의 분포입니다.
- reward가 세는 목표
- $\gamma$의 값
