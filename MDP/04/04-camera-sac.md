# 04. 카메라의 학습과 Soft Actor-Critic

> [03](../03/03-camera-mdp.md)의 Markov decision process에서, 전이를 모르는 agent가 겪은 일로 policy를 배우는 구조를 세웁니다.

## 1. 문제 상황

03은 카메라를 조종하는 agent와 그 agent가 놓인 세계를 Markov decision process로 적었습니다. 세계와 목표는 다섯 가지로 적혔습니다. state space $\mathcal S$, action space $\mathcal A$, 전이 $\mathcal P^a$, reward function $\mathcal R^a_s$, discount $\gamma$입니다. 이 문서는 그 agent가 더 나은 policy를 찾아가는 방법을 세웁니다.

03에서 agent가 고르는 action은 카메라의 각가속도이고, 각속도는 state에 담깁니다. agent는 결정 간격 $\Delta$마다 action을 고릅니다. $n$번째 결정 시각 $n\Delta$의 state와 action은 $S_n$과 $A_n$이고, 그 간격의 reward는 $R_{n+1}$입니다.

초파리가 화면 밖으로 나간 뒤의 state는 $s_{\mathrm{end}}$입니다. $s_{\mathrm{end}}$에 놓이면 어떤 action을 골라도 거기에 머물고, 그 뒤의 reward는 $0$입니다. 03의 7절은 reward의 크기에 한계 $R_{\max}$를 두었습니다.

03의 전제 넷과 03이 고른 것들은 그대로 둡니다. 여기에 전제를 하나 더하고, 더 두는 가정 둘은 쓰는 자리에서 밝힙니다.

5. agent는 전이 $\mathcal P^a$와 reward function $\mathcal R^a_s$를 모릅니다. agent가 보는 것은 결정 간격마다 겪은 일, 곧 결정 시각의 state와 고른 action, 그 간격에 받은 reward, 다음 결정 시각의 state뿐입니다.

전제 5는 03에서 끌어낸 것이 아니라 이 문서가 두는 가정입니다. 03과 어긋나지는 않습니다. 03의 11절은 초파리의 성질과 reward가 세는 목표를 정하지 않고 남겼습니다. 전이의 값은 초파리의 성질에, reward function의 값은 그 성질과 reward가 세는 목표 모두에 달려 있습니다.

이 가정이 깨지는 경우도 있습니다. 초파리가 나는 규칙과 reward의 식을 agent에게 미리 알려 주는 경우입니다. 그러면 agent는 전이와 reward function을 스스로 계산할 수 있습니다. 이 문서는 그런 경우를 다루지 않습니다.

03은 두 가지를 이 문서로 넘겼습니다. 03의 3절은 action을 확률로 뽑는 규칙을 쓰는 까닭이 학습 중의 탐색에 있다고만 했습니다. 03의 9절은 value를 신경망으로 근사하면 되풀이한 값들이 모인다는 보장이 없다고 하고, 그 문제를 넘겼습니다. 이 문서는 앞의 것을 3절에서, 뒤의 것을 4절에서 다룹니다.

## 2. 막힘

03의 9절은 Bellman optimality equation의 해가 하나뿐이라는 데서 끝났습니다. Bellman 연산 $\mathcal T$를 되풀이하면 어디서 시작해도 그 해로 모입니다. 이 되풀이를 value iteration이라 했습니다.

그런데 $\mathcal T$를 한 번 하려면 전이로 평균해야 합니다.

$$\mathcal T v(s)=\sup_{a\in\mathcal A}\Big(\mathcal R^a_s+\gamma\int_{\mathcal S}v(s')\,\mathcal P^a(s,ds')\Big)$$

전제 5에 따라 agent는 이 식의 $\mathcal P^a$와 $\mathcal R^a_s$를 모릅니다. 그래서 $\mathcal T$를 계산할 수 없고, value iteration은 여기서 멈춥니다. 이것이 첫째 막힘입니다.

agent가 대신 얻는 것은 겪은 일입니다. 결정 시각마다 전이가 퍼뜨리는 여러 갈래 가운데 한 갈래를 겪습니다. 그리고 그 갈래 끝에서 받은 reward와 닿은 state를 봅니다.

![그림 1. Bellman 연산이 쓰는 것과 agent가 겪는 것](figures/04-fig01-one-branch.svg)

> 그림 1. 왼쪽은 Bellman 연산이 쓰는 것으로, state $s$에서 action $a$를 고른 뒤 전이로 퍼진 갈래 전체입니다. 오른쪽은 agent가 겪는 것으로, 그 가운데 한 갈래와 그 끝에서 본 reward $r$과 state $s'$뿐입니다.

**Notation.** 한 운동에서 겪은 값은 소문자로 적습니다. 결정 시각의 state $s$, 고른 action $a$, 그 간격의 reward $r$, 다음 결정 시각의 state $s'$입니다. 01의 4절에서 본 대로, 운동 하나를 정했을 때의 값입니다. 같은 글자를 함수의 자리에 쓸 때는 그 자리에 놓는 state나 action 하나를 뜻합니다.

둘째 막힘은 겪은 일이 알려 주는 범위에서 나옵니다. 겪은 일 하나가 알려 주는 것은 state와 action의 한 쌍의 일뿐입니다. 그런데 03의 state와 action은 끊김 없이 이어진 값입니다. 그래서 겪지 않은 쌍이 거의 전부입니다.

셋째 막힘은 action을 고르는 일에서 나오고, 두 가지입니다. 하나는 $\mathcal T$의 sup입니다. action이 이어진 값이라, 가장 좋은 action을 찾는 일 자체가 매번 푸는 최적화 문제입니다. 03의 9절이 적었듯, 가장 큰 값에 닿는다는 보장도 없습니다.

다른 하나는 탐색입니다. sup에 닿는 action이 있을 때, state마다 그 action을 고른다고 해 봅니다. 그러면 같은 state에서 늘 같은 action을 고르게 됩니다.

이렇게 고르면 겪은 쌍은 state마다 그 action의 둘레에만 놓입니다. 그래서 다른 action이 더 나은지는 겪은 일로 알 수 없습니다. 03의 3절이 확률로 뽑는 까닭을 탐색에 둔 것이 이것입니다.

![그림 2. 늘 같은 action을 고를 때와 확률로 뽑을 때](figures/04-fig02-exploration.svg)

> 그림 2. action이 셋뿐이라고 줄여 그렸고, 막대는 state $s$에서 action마다 배운 값, 점선은 실제 값입니다. 왼쪽처럼 늘 같은 action을 고르면 그 action의 막대만 점선에 닿고, 오른쪽처럼 확률로 뽑으면 세 막대가 모두 닿습니다.

정리하면 막힘은 셋입니다.

- 전이와 reward function을 몰라 Bellman 연산을 계산할 수 없습니다.
- 겪은 일 하나는 한 쌍만 알려 주는데, 겪지 않은 쌍이 거의 전부입니다.
- 매번 sup을 풀어야 하고, 그 sup을 따르면 탐색이 일어나지 않습니다.

이 문서의 3절은 셋째 막힘을 목표를 바꾸는 선택으로 다룹니다. 매번 하는 계산은 그 선택 뒤에도 다른 꼴로 남습니다. 그 계산은 5절의 actor가 맡습니다. 첫째와 둘째 막힘은 4절이 표본과 신경망으로 다룹니다.

## 3. Entropy를 더한 목표

03의 policy도 이미 action의 분포입니다. 그러나 분포를 골라도 action-value의 평균은 가장 좋은 action의 값을 넘지 못합니다. 그러므로 가장 좋은 값은 action 하나를 고르는 sup과 같습니다. 그래서 분포를 고르는 것만으로는 셋째 막힘이 풀리지 않습니다.

이 문서는 목표에 분포가 퍼진 정도를 더해 셉니다. 이것은 문제 상황이 정하지 않는 선택입니다. 퍼진 정도를 무엇으로 잴지와, 그것을 얼마나 무겁게 셀지도 이 선택에 듭니다.

action은 yaw와 pitch의 두 성분을 가집니다. 그래서 action의 구역에는 평면의 넓이가 있습니다. 퍼진 정도를 재려면 action 둘레의 확률이 그 넓이에 비해 얼마나 큰지, 곧 밀도가 필요합니다. 확률이 넓은 구역에 얇게 퍼질수록 밀도는 낮아집니다.

**Notation.** policy $\pi$가 밀도를 가지면 그 밀도를 $\pi(a\mid s)$로 적습니다. 03의 10절에서 $\pi(a\mid s)$는 action이 몇 개뿐일 때의 확률이었고, 이 문서에서는 밀도입니다. $da$는 action의 두 성분이 이루는 평면의 넓이입니다. 03의 $\pi(H\mid s)$는 이 밀도를 구역 $H$ 위에서 적분한 값입니다.

$$\pi(H\mid s)=\int_H\pi(a\mid s)\,da$$

구역 $H$에 뽑힐 확률은 그 위의 밀도를 넓이로 모은 것입니다.

**Notation.** state $s$에서 policy $\pi$가 action을 퍼뜨린 정도를 다음 값으로 재고, $s$에서 $\pi$의 entropy라 합니다.

$$-\int_{\mathcal A}\log\pi(a\mid s)\;\pi(a\mid s)\,da$$

밀도가 낮은 채로 넓게 퍼질수록 $-\log\pi$가 커지므로, 이 값도 커집니다. 밀도가 없는 분포의 entropy는 $-\infty$로 둡니다. 한 점에 확률이 모인 것처럼 넓이 위로 퍼지지 않은 몫이 있는 분포를, 가장 덜 퍼졌다고 세는 관례입니다.

action의 범위도 정해야 합니다. 범위의 넓이가 끝없으면 entropy도 끝없이 커질 수 있습니다. 그러면 퍼진 정도를 더한 값이 유한하지 않습니다. 03의 2절은 $\mathcal A$의 범위를 문제 상황이 정하지 않는다고 했고, 03의 11절은 이것을 정해지지 않고 남는 것에 넣었습니다.

그래서 이 문서는 03이 남긴 이 선택을 넓이가 유한한 범위로 고릅니다. 그 넓이는 $|\mathcal A|$로 적습니다. 범위의 값과 모양은 여전히 정하지 않습니다.

이제 한 state에서 무엇을 고를지 봅니다. state $s$에서 action마다 값 $q(s,a)$가 하나씩 주어졌고, 그 크기에 한계가 있다고 합니다. 03의 action-value처럼, 그 action을 고른 뒤 받을 것의 평균으로 읽으면 됩니다.

분포 $\pi(\cdot\mid s)$를 고를 때의 값은, 고른 action의 $q$의 평균에 entropy의 $\alpha$배를 더한 것입니다. 이것을 분포의 값이라 부릅니다. $\alpha$는 양수이고, 퍼진 정도를 얼마나 무겁게 셀지를 정합니다.

$$\int_{\mathcal A}\Big(q(s,a)-\alpha\log\pi(a\mid s)\Big)\,\pi(a\mid s)\,da$$

괄호의 앞 항을 모으면 $q$의 평균이고, 뒤 항을 모으면 entropy의 $\alpha$배입니다.

분포의 값을 가장 크게 하는 분포를 찾으려고, 괄호 안을 log 하나로 묶습니다.

$$q(s,a)-\alpha\log\pi(a\mid s)=-\alpha\log\frac{\pi(a\mid s)}{e^{q(s,a)/\alpha}}$$

그러면 $\pi$가 견줄 상대로 $e^{q/\alpha}$가 나옵니다. 이것을 분포로 만들려면, 적분이 $1$이 되도록 나눠야 합니다. 이렇게 만든 분포를 $\pi_q$로 적습니다.

$$\pi_q(a\mid s)=\frac{e^{q(s,a)/\alpha}}{\displaystyle\int_{\mathcal A}e^{q(s,b)/\alpha}\,db}$$

$b$는 적분 안에서 움직이는 action입니다. 분모는 유한한 양수입니다. 범위의 넓이가 유한하고 $q$의 크기에 한계가 있기 때문입니다.

이 식에 log를 씌워, $q$를 $\pi_q$와 분모로 적습니다. 이것을 분포의 값에 넣으면, 값은 다음과 같이 둘로 나뉩니다. 이 식을 3절의 나눔이라 부릅니다.

$$\begin{aligned}\int_{\mathcal A}\Big(q(s,a)-\alpha\log\pi(a\mid s)\Big)\pi(a\mid s)\,da&=\alpha\log\int_{\mathcal A}e^{q(s,b)/\alpha}\,db\\&\quad-\alpha\,\mathrm{KL}\big(\pi(\cdot\mid s)\,\big\|\,\pi_q(\cdot\mid s)\big)\end{aligned}$$

**Notation.** 둘째 항의 $\mathrm{KL}$은 KL divergence이고, 두 분포가 얼마나 다른지를 잽니다.

$$\mathrm{KL}\big(\pi(\cdot\mid s)\,\big\|\,\pi_q(\cdot\mid s)\big)=\int_{\mathcal A}\log\frac{\pi(a\mid s)}{\pi_q(a\mid s)}\;\pi(a\mid s)\,da$$

KL divergence는 $0$ 이상이고, 두 분포가 같을 때만 $0$입니다. 이 사실은 확률론 교과서에서 빌립니다. 밀도가 없는 분포의 KL divergence를 $+\infty$로 두는 것도 교과서의 정의입니다. 그때 분포의 값은 $-\infty$이므로, 3절의 나눔은 이때도 맞습니다.

첫째 항은 $\pi$와 상관이 없습니다. 그래서 분포의 값은 둘째 항이 $0$일 때, 곧 $\pi(\cdot\mid s)$가 $\pi_q(\cdot\mid s)$일 때만 가장 큽니다. 그때의 값은 첫째 항입니다.

**Theorem 1**

$q(s,\cdot)$의 크기에 한계가 있으면, state $s$에서 분포의 값을 가장 크게 하는 분포는 $\pi_q(\cdot\mid s)$ 하나이고, 그 값은 다음과 같습니다.

$$\boxed{\max_{\pi}\int_{\mathcal A}\Big(q(s,a)-\alpha\log\pi(a\mid s)\Big)\pi(a\mid s)\,da=\alpha\log\int_{\mathcal A}e^{q(s,b)/\alpha}\,db}$$

오른쪽을 Theorem 1의 최댓값이라 부릅니다. 03의 sup과 달리, 가장 큰 값에 늘 닿습니다.

$q$가 어디서나 $0$이면 분포의 값은 entropy의 $\alpha$배입니다. 이때 $\pi_q$는 범위 전체에 고르게 퍼진 분포입니다. 그래서 entropy는 고르게 퍼뜨릴 때 가장 큽니다. 그 값은 Theorem 1의 최댓값을 $\alpha$로 나눈 $\log|\mathcal A|$입니다.

$\pi_q$의 밀도는 어디서나 $0$보다 큽니다. 그래서 넓이가 $0$보다 큰 어느 구역에도 $0$보다 큰 확률을 줍니다. 그러면 겪은 쌍이 action의 어느 구역에도 놓일 수 있습니다. 탐색은 목표 바깥에 덧붙인 장치가 아니라 목표 안에서 나옵니다.

$\alpha$가 작아질수록 $\pi_q$는 $q$가 큰 action 쪽으로 모이고, Theorem 1의 최댓값은 $q(s,\cdot)$의 sup에 가까워집니다. 위로는 Theorem 1의 최댓값이 $\alpha\log|\mathcal A|$에 그 sup을 더한 값을 넘지 않습니다.

Theorem 1의 최댓값을 아래로 막을 때는, $q$가 sup보다 조금 작은 값을 넘는 구역만 적분해도 됩니다. 그래서 그 구역의 넓이가 $0$보다 크면, $\alpha$가 작아질수록 Theorem 1의 최댓값은 sup에 얼마든지 가까워집니다. 그 넓이가 $0$보다 큰 것은 $q(s,\cdot)$가 끊김 없이 이어지고, 범위의 어느 점에서든 그 둘레의 범위가 $0$보다 큰 넓이를 가질 때입니다.

![그림 3. q에서 만든 분포와 03의 sup](figures/04-fig03-pi-q.svg)

> 그림 3. 가로는 action의 한 성분이고, 점선이 $q(s,\cdot)$, 굵은 곡선과 회색 곡선이 $\alpha$가 작을 때와 클 때의 $\pi_q$입니다. 세로선은 $q(s,\cdot)$가 가장 큰 action이고, $\alpha$가 작을수록 $\pi_q$가 그 둘레로 모입니다.

$\pi_q$가 얼마나 좁게 모일 수 있는지도 $\pi_q$의 식에서 나옵니다. 이 한계는 뒤에서 가장 좋은 policy를 찾을 때 씁니다. $q(s,\cdot)$의 크기가 $M$을 넘지 않으면, 분모와 분자에 다음 한계가 있습니다.

$$|\mathcal A|\,e^{-M/\alpha}\le\int_{\mathcal A}e^{q(s,b)/\alpha}\,db,\qquad e^{q(s,a)/\alpha}\le e^{M/\alpha}$$

분모는 왼쪽 식처럼 아래로 막히고, 분자는 오른쪽 식처럼 위로 막힙니다. 그래서 $\pi_q$의 밀도와 entropy는 다음을 만족합니다.

$$\pi_q(a\mid s)\le\frac{e^{2M/\alpha}}{|\mathcal A|},\qquad-\int_{\mathcal A}\log\pi_q(a\mid s)\;\pi_q(a\mid s)\,da\ \ge\ \log|\mathcal A|-\frac{2M}{\alpha}$$

밀도는 어디서나 한계를 넘지 않습니다. 그래서 $-\log\pi_q$는 어디서나 그 한계의 log의 음수 이상입니다. 그 평균인 entropy에도 $q$의 크기의 한계와 넓이로 정해지는 하한이 있습니다.

이제 한 state의 선택을 결정 시각 전체로 넓힙니다. 03의 return에 결정 시각마다의 entropy의 항을 더하려고 합니다. 그러려면 먼저 어떤 policy를 다룰지 정해야 합니다.

이 문서는 $s_{\mathrm{end}}$가 아닌 모든 state에서 밀도가 있고, entropy가 같은 수 이상인 policy를 다룹니다. 그 수는 policy마다 달라도 됩니다. 이 policy들을 다루는 policy라 부릅니다.

이것은 선택입니다. 이렇게 한정해도 잃는 것이 없다는 것은, 뒤에서 entropy를 더한 Bellman 연산의 고정점을 얻은 뒤에 확인합니다.

이렇게 한정하면 value가 유한해집니다. $-\log\pi$의 크기의 평균을, 밀도가 $1$보다 작은 곳에서 모은 것과 큰 곳에서 모은 것으로 나눕니다.

작은 곳에서는 밀도에 그 log의 음수를 곱한 값이 $1/e$를 넘지 않습니다. 그래서 이곳에서 모은 것은 넓이 $|\mathcal A|$를 $e$로 나눈 값을 넘지 않습니다. 큰 곳에서 모은 것은 작은 곳에서 모은 것에서 entropy를 뺀 것이어서, entropy의 하한이 막습니다.

그래서 결정 시각마다 더하는 항의 크기의 평균에, state와 상관없는 한계가 생깁니다. 평균과 무한한 합의 순서를 바꾸는 것은 교과서에서 빌립니다. 그러면 03의 7절이 $R_{\max}$로 return을 막은 것처럼, entropy를 더한 return의 평균도 유한합니다.

$s_{\mathrm{end}}$에서는 어떤 action을 골라도 결과가 같습니다. 그래서 이 문서는 $s_{\mathrm{end}}$에서의 entropy를 세지 않고, 그곳에서는 밀도도 요구하지 않습니다. 이것도 선택입니다. 이 선택이 치르는 대가는 이 절의 끝에서 봅니다.

**Notation.** 운동 하나를 정하면 $S_n$과 $A_n$은 값 하나씩이 됩니다. 그 값으로 $\log\pi(A_n\mid S_n)$을 계산합니다. 01의 random variable처럼 적으면, 이것은 실수의 event $B$에 $\Omega$의 다음 event를 대응시킨 것입니다.

$$(S_n,A_n)^{-1}\Big(\big\{(s,a):\log\pi(a\mid s)\in B\big\}\Big)$$

$\log\pi(A_n\mid S_n)$이 $B$ 안에 드는 운동들의 event입니다. $S_n$과 $A_n$을 묶은 $(S_n,A_n)$도 01의 random variable과 같은 꼴의 대응입니다. 그 정의는 확률론 교과서에서 빌립니다.

**Definition 1 — Entropy를 더한 return, value, action-value**

다루는 policy $\pi$를 따를 때

$$\boxed{G^\alpha_n=\sum_{j=0}^{\infty}\gamma^j\Big(R_{n+j+1}-\alpha\log\pi(A_{n+j}\mid S_{n+j})\Big)}$$

를 entropy를 더한 return이라 합니다. 다만 $S_{n+j}$가 $s_{\mathrm{end}}$인 항에서는 $-\alpha\log\pi$를 더하지 않습니다. 그리고

$$v^\alpha_\pi(s)=\mathbb E\big[G^\alpha_n\ \big|\ S_n^{-1}(\{s\})\big],\qquad q^\alpha_\pi(s,a)=\mathbb E\big[R_{n+1}+\gamma\,G^\alpha_{n+1}\ \big|\ S_n^{-1}(\{s\})\cap A_n^{-1}(\{a\})\big]$$

를 entropy를 더한 value와 action-value라 합니다.

조건으로 건 event의 확률은 $0$일 수 있습니다. 그때의 조건부 평균은 03의 4절처럼 확률론 교과서의 정의를 빌려 읽습니다. 그런 평균은 확률이 $0$인 몫을 빼고서만 하나로 정해집니다. 그래서 이 문서는 전이와 policy의 식으로 정해지는 것을 고릅니다.

03의 8절에서처럼, policy를 정하면 이 평균은 출발한 결정 시각과 상관없이 정해집니다. 앞에서 본 대로 다루는 policy에서는 $v^\alpha_\pi$와 $q^\alpha_\pi$에 state와 상관없는 크기의 한계가 있습니다.

$S_n$이 $s$인 운동들에서 $-\log\pi(A_n\mid S_n)$의 평균은 $s$에서의 entropy입니다. 그래서 $v^\alpha_\pi(s)$는 03의 return의 평균에, 결정 시각마다의 entropy의 $\alpha$배를 할인해 더한 값입니다.

action-value는 첫 action을 이미 골랐으므로 그 결정의 entropy를 세지 않습니다. 이것도 선택입니다. $s_{\mathrm{end}}$에서는 그 뒤의 reward도 더할 항도 없으므로 value와 action-value가 $0$입니다.

entropy를 더한 Bellman expectation equation은 03의 8절처럼 return을 나누는 데서 나옵니다. $S_n$이 $s_{\mathrm{end}}$가 아닌 운동에서는, 첫 결정의 entropy의 항과 첫 간격의 reward와 그 뒤의 return으로 나뉩니다.

$$G^\alpha_n=-\alpha\log\pi(A_n\mid S_n)+R_{n+1}+\gamma\,G^\alpha_{n+1}$$

나머지는 03의 Theorem 2와 같은 논증입니다. 다음 state가 $s'$이면, 03의 Theorem 1과 reward function에 따라 그 뒤의 평균은 $v^\alpha_\pi(s')$입니다. 이것을 전이의 확률로 평균하면 $q^\alpha_\pi$가 나옵니다.

state $s$에서는 action을 policy가 뽑습니다. 그래서 $v^\alpha_\pi$는 $q^\alpha_\pi$에서 entropy의 항을 함께 세어 policy로 평균한 것입니다.

**Theorem 2**

다루는 policy $\pi$를 따를 때 다음이 성립합니다. 둘째 식은 $s$가 $s_{\mathrm{end}}$가 아닐 때의 것이고, $s_{\mathrm{end}}$에서는 $v^\alpha_\pi$가 $0$입니다.

$$\boxed{q^\alpha_\pi(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}v^\alpha_\pi(s')\,\mathcal P^a(s,ds'),\qquad v^\alpha_\pi(s)=\int_{\mathcal A}\Big(q^\alpha_\pi(s,a)-\alpha\log\pi(a\mid s)\Big)\pi(a\mid s)\,da}$$

이것을 entropy를 더한 Bellman expectation equation이라 합니다. 둘째 식의 오른쪽은 분포의 값에서 $q$를 $q^\alpha_\pi$로 둔 것입니다.

전제 5 아래에서는 value보다 action-value 쪽으로 식을 묶는 것이 쓸모 있습니다. $q$만 있으면 Theorem 1의 $\pi_q$를 만들 수 있지만, $v$로 policy를 고르려면 전이와 reward function이 필요하기 때문입니다.

Theorem 2의 두 식을 $q$ 쪽으로 묶으면, $q$ 하나를 넣어 새 $q$를 얻는 연산이 됩니다. 이 연산을 $\pi$의 평가 연산이라 하고 $\mathcal T^\alpha_\pi$로 적습니다.

$$\mathcal T^\alpha_\pi q(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}\int_{\mathcal A}\Big(q(s',b)-\alpha\log\pi(b\mid s')\Big)\pi(b\mid s')\,db\;\mathcal P^a(s,ds')$$

$s'$이 $s_{\mathrm{end}}$이면 action에 걸친 안쪽 적분을 $0$으로 둡니다. Theorem 2에 따르면 $q^\alpha_\pi$는 이 연산을 해도 바뀌지 않습니다.

agent가 찾는 것은 이 value를 가장 크게 하는 policy입니다. 그래서 03의 9절처럼 policy에 걸친 상한을 둡니다.

**Definition 2 — Entropy를 더한 optimal value**

$$v^\alpha_*(s)=\sup_\pi v^\alpha_\pi(s),\qquad q^\alpha_*(s,a)=\sup_\pi q^\alpha_\pi(s,a)$$

를 entropy를 더한 optimal value와 optimal action-value라 합니다. sup은 다루는 policy 전체에 걸쳐 잡습니다.

Theorem 1에 따르면 state마다 분포를 $\pi_q$로 바꿀 때 분포의 값이 가장 큽니다. 그 값은 Theorem 1의 최댓값입니다. 그래서 평가 연산의 안쪽 적분 자리에 Theorem 1의 최댓값을 넣은 연산을 둡니다.

$$\mathcal T^\alpha q(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}\alpha\log\int_{\mathcal A}e^{q(s',b)/\alpha}\,db\;\mathcal P^a(s,ds')$$

이 연산을 entropy를 더한 Bellman 연산이라 합니다. 여기서도 $s'$이 $s_{\mathrm{end}}$이면, $s'$에서 잡은 Theorem 1의 최댓값 자리를 $0$으로 둡니다.

03의 Theorem 4는 두 value의 차이를 줄였습니다. 두 연산도 그처럼 state와 action의 두 함수의 차이를 줄입니다. 평가 연산에서는 두 함수의 차이가 policy와 전이의 확률로 평균된 뒤 $\gamma$배가 됩니다. 확률로 평균한 차이는 가장 큰 차이를 넘지 않습니다.

entropy를 더한 Bellman 연산에서는 Theorem 1의 최댓값의 차이를 봅니다. 두 함수 $q_1$, $q_2$의 가장 큰 차이를 $q_2$에 더하면, 어디서나 $q_1$ 이상입니다. 그래서 다음이 차례로 성립합니다. 여기서 sup은 모든 state와 action에 걸쳐 잡습니다.

$$\begin{aligned}\int_{\mathcal A}e^{q_1(s',b)/\alpha}\,db&\le e^{\sup|q_1-q_2|/\alpha}\int_{\mathcal A}e^{q_2(s',b)/\alpha}\,db\\\alpha\log\int_{\mathcal A}e^{q_1(s',b)/\alpha}\,db&\le\alpha\log\int_{\mathcal A}e^{q_2(s',b)/\alpha}\,db+\sup|q_1-q_2|\end{aligned}$$

첫 줄은 $b$마다 성립하는 부등식을 적분한 것이고, 둘째 줄은 첫 줄에 log를 씌우고 $\alpha$를 곱한 것입니다. $q_1$과 $q_2$를 바꿔도 같습니다. 그래서 Theorem 1의 최댓값의 차이는 가장 큰 차이를 넘지 않습니다. 이것을 전이의 확률로 평균하고 $\gamma$를 곱하면 같은 꼴을 얻습니다.

**Theorem 3**

다루는 policy $\pi$와, state와 action의 함수로서 크기에 한계가 있는 두 함수 $q_1$, $q_2$에서 다음이 성립합니다.

$$\boxed{\begin{aligned}\sup_{s,a}\big|\mathcal T^\alpha_\pi q_1(s,a)-\mathcal T^\alpha_\pi q_2(s,a)\big|&\le\gamma\,\sup_{s,a}\big|q_1(s,a)-q_2(s,a)\big|\\\sup_{s,a}\big|\mathcal T^\alpha q_1(s,a)-\mathcal T^\alpha q_2(s,a)\big|&\le\gamma\,\sup_{s,a}\big|q_1(s,a)-q_2(s,a)\big|\end{aligned}}$$

연산을 한 번 할 때마다 두 함수의 가장 큰 차이가 $\gamma$배 이하로 줄어듭니다. $\gamma$는 03의 Definition 6에 따라 1보다 작습니다.

03의 9절처럼 Banach의 고정점 정리를 쓰려면, 두 연산이 크기에 한계가 있는 함수를 다시 그런 함수로 보내야 합니다. $q$의 크기가 $M$을 넘지 않으면, Theorem 1의 최댓값은 $\alpha\log|\mathcal A|-M$과 $\alpha\log|\mathcal A|+M$ 사이에 있습니다.

평가 연산의 안쪽 적분은 $q$의 평균에 entropy의 $\alpha$배를 더한 것입니다. 다루는 policy의 entropy는 하한과 $\log|\mathcal A|$ 사이에 있습니다. 그래서 $q$의 크기에 한계가 있으면, 평가 연산의 안쪽 적분과 Theorem 1의 최댓값이 모두 막힙니다. 두 연산의 결과에도 크기의 한계가 있습니다.

두 연산의 결과가 다시 적분할 수 있는 함수라는 것은 측도론의 조건이고, 교과서에서 빌립니다. 이 조건에는 다음 가정이 필요합니다. 전이와 reward function, policy의 밀도가 state와 action을 따라 가측이라는 가정입니다.

가측이라는 것은 state와 action에 걸쳐 그 값들을 적분할 수 있다는 뜻입니다. 02와 03의 kernel의 정의에는 이 가정이 없으므로, 이 문서가 따로 둡니다.

그러면 Banach의 고정점 정리에 따라, 두 연산은 크기에 한계가 있는 고정점을 하나씩 가집니다. $q^\alpha_\pi$에도 앞에서 본 크기의 한계가 있습니다. 그래서 평가 연산의 고정점은 Theorem 2에 따라 $q^\alpha_\pi$입니다. entropy를 더한 Bellman 연산의 고정점은 $\hat q$로 적습니다.

$\pi_{\hat q}$가 다루는 policy인지 보려면 $\hat q$의 크기의 한계를 알아야 합니다. 이 한계는 $\hat q$가 $\mathcal T^\alpha\hat q$와 같다는 데서 나옵니다. 위에서 본 대로 $\mathcal T^\alpha\hat q$의 크기는, $R_{\max}$에 Theorem 1의 최댓값의 크기의 $\gamma$배를 더한 것을 넘지 않습니다.

$$\sup|\hat q|\le R_{\max}+\gamma\Big(\alpha\big|\log|\mathcal A|\big|+\sup|\hat q|\Big),\qquad \sup|\hat q|\le\frac{R_{\max}+\gamma\,\alpha\,\big|\log|\mathcal A|\big|}{1-\gamma}$$

둘째 식은 첫째 식에서 $\hat q$의 크기를 한쪽으로 모은 것입니다. 이 한계를 $M$으로 두면, 앞에서 본 대로 $\pi_{\hat q}$의 entropy에는 어디서나 같은 하한이 있습니다. 그래서 $\pi_{\hat q}$는 다루는 policy입니다.

이제 $\pi_{\hat q}$를 따를 때의 action-value를 봅니다. $\pi_{\hat q}$의 식에 log를 씌우면, $s_{\mathrm{end}}$가 아닌 $s'$과 모든 $a$에서 다음이 성립합니다.

$$\hat q(s',a)-\alpha\log\pi_{\hat q}(a\mid s')=\alpha\log\int_{\mathcal A}e^{\hat q(s',b)/\alpha}\,db$$

왼쪽을 $\pi_{\hat q}$로 평균하면 평가 연산의 안쪽 적분이고, 오른쪽은 entropy를 더한 Bellman 연산이 $s'$에서 잡는 값입니다. 그래서 $\hat q$에서 두 연산의 결과가 같습니다. 따라서 $\hat q$는 $\pi_{\hat q}$의 평가 연산의 고정점이기도 합니다. 고정점은 하나뿐이므로, $\pi_{\hat q}$의 action-value는 $\hat q$입니다.

다루는 policy $\pi$ 하나를 아무것이나 잡습니다. Theorem 1에 따르면 분포의 값은 Theorem 1의 최댓값을 넘지 않습니다. 그래서 어떤 $q$에서도 $\mathcal T^\alpha_\pi q$는 $\mathcal T^\alpha q$를 넘지 않습니다.

또 $\mathcal T^\alpha$는 $q$를 키우면 결과도 커집니다. $q$에 $0$ 이상의 상수를 더하면, $s_{\mathrm{end}}$가 아닌 $s'$에서는 Theorem 1의 최댓값이 그 상수만큼 커지고 $s_{\mathrm{end}}$ 자리는 $0$에 머뭅니다. 그래서 결과는 많아야 그 상수의 $\gamma$배만큼 커집니다. 아래에서 상수가 $0$ 이상이어야 하는 까닭이 이것입니다.

$q^\alpha_\pi$가 어딘가에서 $\hat q$보다 크다고 해 봅니다. 그러면 둘의 차이의 sup은 $0$보다 크고, 다음이 차례로 성립합니다.

$$q^\alpha_\pi=\mathcal T^\alpha_\pi q^\alpha_\pi\le\mathcal T^\alpha q^\alpha_\pi\le\mathcal T^\alpha\Big(\hat q+\sup\big(q^\alpha_\pi-\hat q\big)\Big)\le\hat q+\gamma\,\sup\big(q^\alpha_\pi-\hat q\big)$$

양변에서 $\hat q$를 빼고 sup을 잡으면, 차이의 sup이 자기의 $\gamma$배를 넘지 않습니다. $\gamma$가 1보다 작으므로, 이것은 차이의 sup이 $0$보다 크다는 것과 맞지 않습니다. 그래서 $q^\alpha_\pi$는 어디서나 $\hat q$를 넘지 않습니다.

value도 같습니다. $s_{\mathrm{end}}$가 아닌 $s$에서 $v^\alpha_\pi(s)$는 $q$를 $q^\alpha_\pi$로 둔 분포의 값입니다. 그래서 $q$를 $\hat q$로 둔 분포의 값을 넘지 않습니다. 그것은 다시 Theorem 1의 최댓값을 넘지 않고, $\pi_{\hat q}$에서는 두 곳 모두 등호입니다.

**Theorem 4**

entropy를 더한 optimal action-value는 $\hat q$이고, 다음이 성립합니다. 둘째 식은 $s$가 $s_{\mathrm{end}}$가 아닐 때의 것이고, $s_{\mathrm{end}}$에서는 $v^\alpha_*$가 $0$입니다.

$$\boxed{q^\alpha_*(s,a)=\mathcal R^a_s+\gamma\int_{\mathcal S}v^\alpha_*(s')\,\mathcal P^a(s,ds'),\qquad v^\alpha_*(s)=\alpha\log\int_{\mathcal A}e^{q^\alpha_*(s,b)/\alpha}\,db}$$

그리고 $\pi_{q^\alpha_*}$는 다루는 policy이고, 이 policy를 따르면 value가 $v^\alpha_*$입니다.

이것을 entropy를 더한 Bellman optimality equation이라 합니다. 03의 Theorem 3은 측도론의 조건과 증명을 빌려 왔지만, Theorem 4는 위의 전개로 얻었습니다. sup 자리에 Theorem 1의 최댓값이 들어가, 03의 Theorem 3이 빌린 증명이 필요 없어졌기 때문입니다.

이 전개가 빌린 것은 KL divergence의 성질과, 조건부 평균과 무한한 합에 관한 확률론의 결과입니다. 가측성의 조건과 Banach의 고정점 정리도 빌렸습니다.

다루는 policy 밖의 policy도 $\hat q$를 넘지 못합니다. 그런 policy는 밀도가 없거나 entropy가 끝없이 작아집니다. 그래서 value를 다시 적습니다. entropy를 더한 return의 $-\alpha\log\pi$ 자리에 그 state의 entropy의 $\alpha$배를 넣습니다.

다루는 policy에서는 두 value가 같고, 밖의 policy에서는 이 value가 $-\infty$일 수 있습니다. $-\infty$를 허락한 평균의 정의는 교과서에서 빌립니다.

entropy가 $\log|\mathcal A|$를 넘지 않으므로, 이 value는 위로 한계를 가집니다. 그래서 $q^\alpha_\pi$가 $\hat q$를 넘는 양의 sup도 유한합니다. 그다음은 위의 비교와 같습니다. 다만 Theorem 1은 $q^\alpha_\pi$가 아니라, 크기에 한계가 있는 $\hat q$에 그 sup을 더한 함수에 씁니다.

그러므로 이 문제 상황에서는 policy를 다루는 policy로 한정해도 잃는 것이 없습니다. 이것은 reward의 한계 $R_{\max}$와 유한한 넓이 덕입니다. 가장 좋은 policy는 다루는 policy 안에 있고, 그 밖의 어느 policy도 그보다 낫지 않습니다.

대신 agent가 크게 하려는 것이 바뀝니다. $\pi_{q^\alpha_*}$는 03의 return의 최적이 아니라 entropy를 더한 return의 최적입니다. policy 하나를 정하면 두 목표의 차이는, 결정 시각마다의 entropy를 할인해 모은 평균의 $\alpha$배입니다.

$\alpha$가 작으면 두 목표도 가까워집니다. 할인한 entropy의 합은 위로 한계가 있고, 다루는 policy마다 아래로도 한계가 있습니다. 그래서 $\alpha$를 $0$에 가깝게 하면, $v^\alpha_*$와 $\pi_{q^\alpha_*}$의 03의 value는 모두 다루는 policy들의 03의 value의 sup으로 갑니다. 그 sup이 늘 같은 action을 고르는 policy까지 넣은 03의 $v_*$와 같은지는, 이 문서가 보이지 않습니다.

$s_{\mathrm{end}}$에서 entropy를 세지 않는 선택에도 대가가 있습니다. entropy는 음수일 수 있으므로, 초파리를 화면에 둔 간격마다 평균으로 음수가 더해질 수 있습니다. 그 크기가 reward보다 크면, entropy를 더한 목표는 초파리를 빨리 놓치는 policy를 낫게 셉니다. $s_{\mathrm{end}}$에 놓이면 더할 것이 $0$이기 때문입니다.

또 entropy는 action을 재는 눈금에 달려 있습니다. 성분마다 같은 각가속도를 두 배의 수로 적는 눈금을 쓴다고 해 봅니다. 그러면 범위의 넓이가 네 배가 되고, entropy는 $\log 4$만큼 커집니다.

이 차이는 초파리를 화면에 둔 간격마다 더해지므로, 오래 붙잡는 policy일수록 많이 더해집니다. 그래서 entropy를 더한 목표의 최적 policy가 눈금에 따라 달라질 수 있습니다.

## 4. 겪은 일로 배우는 action-value

3절의 평가 연산은 전이로 평균해야 합니다. 그래서 전제 5에 따라 agent는 이 연산을 계산할 수 없습니다. 그러나 평균을 낼 표본은 겪을 때마다 하나씩 생깁니다.

**Notation.** 배우는 중의 action-value를 $q$로 적고, 지금의 policy를 $\pi$로 적습니다. 한 간격을 겪은 뒤 다음 값을 만들어 표본값이라 부릅니다.

$$r+\gamma\Big(q(s',a')-\alpha\log\pi(a'\mid s')\Big)$$

$a'$은 다음 state $s'$에서 agent가 지금의 policy로 따로 뽑은 action입니다. 세계에 내보내지 않고, 표본값을 만드는 데만 씁니다. $s'$이 $s_{\mathrm{end}}$이면 괄호 안을 $0$으로 둡니다. 운동들에 걸쳐 평균할 때는 $r$과 $s'$ 자리에 $R_{n+1}$과 $S_{n+1}$을, $a'$ 자리에 그 운동에서 따로 뽑은 action을 넣어 읽습니다.

여기서부터 $\Omega$의 원소 하나는 03의 것에 더해, agent가 따로 뽑은 action과 배우는 동안 바꾸는 값까지 담습니다. 배우는 동안 action을 고르는 규칙은 지난 reward에 따라 바뀝니다. 그래서 그 규칙은 03의 Definition 3이 말하는 policy가 아닐 수 있습니다.

그래도 전이와 reward function은 그대로 씁니다. 03의 전제 2부터 4는 그 뒤가 지금의 state와 지금부터 고르는 action으로 정해진다고 말할 뿐입니다. action을 어떤 규칙으로 골랐는지는 말하지 않습니다. 그래서 이 문서는 전제 2부터 4를, 미래를 보지 않는 규칙이면 무엇으로 action을 골라도 성립하는 말로 읽습니다.

이렇게 읽는 것도 가정입니다. 초파리가 다음에 어디로 갈지를 미리 알고 action을 고르는 규칙에서는 이 가정이 깨집니다. 전제 5에 따라 agent가 보는 것은 지난 일뿐입니다. 그래서 agent의 규칙은 미래를 보지 않습니다.

**Notation.** 결정 시각 $n\Delta$의 action을 고르기 전까지 일어난 일에 관한 event를 $E$로 적습니다. 03의 4절의 $E$에 더해, 그때까지 받은 reward와 agent 안의 뽑기와 배우는 중의 값도 담습니다. event 여럿이 함께 겹친다는 것은 그 교집합이 비어 있지 않다는 뜻입니다.

이제 표본값의 평균을 봅니다. 결정 시각에 state $s$에서 action $a$를 고른 운동들에서, $R_{n+1}$의 평균은 03의 7절에 따라 $\mathcal R^a_s$입니다. $S_{n+1}$은 03의 Definition 4에 따라 $\mathcal P^a(s,\cdot)$대로 퍼집니다. 위의 가정에 따라 두 사실은 과거 $E$와 상관없이 성립합니다.

다음 state가 $s'$으로 정해지면, $a'$은 $\pi(\cdot\mid s')$대로 퍼집니다. 그래서 $a'$에 걸친 괄호 안의 평균은 평가 연산의 안쪽 적분입니다. 이것을 전이로 평균하면 평가 연산이 나옵니다.

**Theorem 5**

위의 가정 아래, 어느 결정 시각 $n\Delta$에서든 $E$ 안의 모든 운동이 같은 $q$와 같은 $\pi$를 가진다고 합니다. $q$의 크기에는 한계가 있고, $\pi$는 다루는 policy와 같은 조건을 갖춘 kernel이며, $s$는 $s_{\mathrm{end}}$가 아닙니다. 그러면 $E$와 $S_n^{-1}(\{s\})$와 $A_n^{-1}(\{a\})$가 함께 겹칠 때 다음이 성립합니다.

$$\boxed{\mathbb E\Big[\text{표본값}\ \Big|\ E\cap S_n^{-1}(\{s\})\cap A_n^{-1}(\{a\})\Big]=\mathcal T^\alpha_\pi q(s,a)}$$

$q$가 $q^\alpha_\pi$이면, 오른쪽은 Theorem 2에 따라 $q^\alpha_\pi(s,a)$입니다. 여기의 $q^\alpha_\pi$는 평가 연산의 고정점, 곧 $\pi$를 줄곧 따르는 운동에서의 action-value입니다. 그러니 겪을 때마다 $q(s,a)$를 표본값 쪽으로 조금씩 옮기는 일은, 계산하지 못한 평가 연산을 표본으로 되풀이하는 일입니다. Theorem 3에 따라 평가 연산의 되풀이는 $q^\alpha_\pi$로 모입니다.

![그림 4. 표본값들의 평균으로 모이는 q](figures/04-fig04-sample-average.svg)

> 그림 4. 회색 점 하나가 한 번 겪고 만든 표본값이고, 점선이 그 평균, 굵은 선이 $q(s,a)$입니다. 옮기는 비율을 줄여 가면 굵은 선이 점선 가까이로 모입니다.

state와 action이 몇 개뿐이면, 쌍마다 값을 하나씩 적어 둘 수 있습니다. 이렇게 적는 방법을 표라 합니다.

표에서는 옮기는 비율을 알맞게 줄이고 모든 쌍을 끝없이 거듭 겪으면, 이 되풀이가 $q^\alpha_\pi$로 모인다는 결과가 있습니다. 이때 entropy는 넓이가 아니라 개수로 잽니다. 수축하는 연산을 표본으로 되풀이하는 일에 관한 결과를 빌립니다. Jaakkola, Jordan, Singh의 결과와 Tsitsiklis의 결과입니다.

끝없이 거듭 겪으려면 초파리를 놓친 뒤 다시 시작하는 규칙이 있어야 합니다. $s_{\mathrm{end}}$는 한번 놓이면 머무는 state라, 놓친 뒤에는 새로 겪는 일이 없기 때문입니다. 이 규칙은 03에도 이 문서에도 없고, 8절의 정해지지 않고 남는 것에 넣습니다.

다시 시작하는 것은 03의 전이가 아니라, 운동을 새로 하나 시작하는 일입니다. 그래서 학습 중에는 $s_{\mathrm{end}}$ 다음에 $s_{\mathrm{end}}$가 아닌 state가 올 수 있습니다. Theorem 5가 $s_{\mathrm{end}}$를 빼는 까닭이 이것입니다.

그러나 둘째 막힘 때문에 표로는 부족합니다. 표는 겪지 않은 쌍에 값을 주지 않고, 겪지 않은 쌍이 거의 전부이기 때문입니다. 그래서 이 문서는 $q$를 parameter $\theta_q$를 가진 함수, 예를 들어 신경망으로 둡니다. 이것은 선택이고, 한 번 겪은 일이 가까운 state와 action의 값에도 번지게 합니다.

![그림 5. 표와 근사](figures/04-fig05-table-vs-approx.svg)

> 그림 5. 왼쪽과 오른쪽 모두 가로는 state를 한 줄로 줄여 그린 것이고, 점은 겪은 state와 그 값입니다. 왼쪽의 표는 겪은 점에만 값이 생기고, 오른쪽의 근사는 점 사이의 값까지 정합니다.

겪은 일마다 $q(s,a)$와 표본값의 차이의 제곱을 줄이는 쪽으로 $\theta_q$를 고칩니다. 제곱을 쓰는 것은 선택입니다. 그러면 $q(s,a)$는 Theorem 5의 평균 쪽으로 갑니다. 차이의 제곱의 평균을 가장 작게 하는 값이 조건부 평균이기 때문입니다.

이때 표본값은 고정해 두고 $q(s,a)$ 쪽으로만 기울기를 냅니다. 이것도 선택입니다. 이 신경망을 critic이라 합니다.

근사에는 대가가 있습니다. 근사를 쓰면 되풀이 한 번은 평가 연산을 한 뒤, 그 결과를 근사할 수 있는 함수 가운데 가까운 것으로 바꾸는 일이 됩니다.

이 바꿈이 가장 큰 차이를 늘릴 수 있어서, Theorem 3의 수축이 깨질 수 있습니다. 값이 끝없이 커지는 예도 있습니다. 이 예는 Baird의 결과와 Tsitsiklis와 Van Roy의 결과에서 빌립니다.

critic은 가까운 함수로 정확히 바꾸지도 않고, 기울기를 따라 한 걸음씩 옮길 뿐입니다. 03의 9절이 넘긴 문제의 내용이 이것입니다. 이 문서도 보장을 되찾지는 않습니다.

겪은 일은 버리지 않고 모아 두었다가 다시 씁니다. Theorem 5의 오른쪽에는 그 일을 겪을 때 action을 고른 규칙이 들어 있지 않습니다.

그래서 policy가 바뀐 뒤에도 표본값을 만들 수 있습니다. 예전에 겪은 $s$, $a$, $r$, $s'$에 지금의 policy로 $a'$을 새로 뽑으면 됩니다. 이 모음을 겪은 일의 모음이라 부릅니다.

다만 Theorem 5는 $q$와 $\pi$가 그 일의 $r$과 $s'$보다 앞서 정해졌을 때의 것입니다. 모음에서 뽑아 쓸 때의 $q$는 그 일의 $s'$ 뒤에 겪은 일로도 배운 값이고, 지금의 $\pi$도 그렇습니다. 그래서 이 조건이 맞지 않을 수 있습니다. SAC는 이 차이를 따지지 않습니다.

## 5. Policy를 고치는 actor

critic이 지금의 policy의 action-value를 배우면, 다음은 policy를 고칠 차례입니다. Theorem 1에 따르면 state $s$에서 분포의 값을 가장 크게 하는 분포는 $\pi_q$입니다.

그러나 $\pi_q$를 그대로 쓰려면 state마다 분모의 적분을 계산하고, 그 분포에서 action을 뽑아야 합니다. 2절의 셋째 막힘에서 매번 풀던 sup이, 매번 하는 적분과 뽑기로 바뀐 것입니다. 그래서 policy도 parameter $\theta_\pi$를 가진 함수로 두고 $\pi_{\theta_\pi}$로 적습니다. 이 함수를 actor라 하고, $\pi_q$에 다가가도록 고칩니다.

다가가는 방향은 3절의 나눔이 줍니다. 겪은 일의 모음에서 뽑은 state $s$마다, $q$를 critic으로 둔 분포의 값을 키웁니다.

$$\int_{\mathcal A}\Big(q(s,a)-\alpha\log\pi_{\theta_\pi}(a\mid s)\Big)\,\pi_{\theta_\pi}(a\mid s)\,da$$

나눔의 첫째 항은 $\theta_\pi$와 상관이 없습니다. 그래서 이 값을 키우는 일은 $\pi_{\theta_\pi}$와 $\pi_q$의 KL divergence를 줄이는 일입니다. 분모의 적분은 계산하지 않아도 됩니다.

![그림 6. π_q로 다가가는 actor](figures/04-fig06-actor.svg)

> 그림 6. 가로는 action의 한 성분이고, 점선이 $q(s,\cdot)$, 회색 곡선이 지금의 actor, 굵은 곡선이 한 번 고친 actor입니다. 고치면 확률이 $q$가 큰 쪽으로 옮겨 가고, $\pi_q$와의 KL divergence가 줄어듭니다.

분포의 값의 기울기는 표본으로 냅니다. 이 문서는 action을 정해진 분포의 잡음과 $\theta_\pi$로 정해지는 함수로 나누어 뽑는 쪽을 고릅니다. 그러면 $\theta_\pi$가 바뀌어도 잡음의 분포는 그대로입니다. 그래서 잡음으로 만든 action의 기울기가 분포의 값의 기울기를 어림합니다.

이 함수로는 흔히 정규분포의 잡음을 범위 안으로 누르는 함수를 씁니다. 그때 밀도에는 누름의 보정이 들어갑니다. 잡음으로 만든 기울기의 어림이 맞다는 것은 미분과 평균의 순서를 바꾸는 교과서의 결과에서 빌립니다. $q$가 action을 따라 바뀌는 기울기를 쓰므로, critic은 action을 따라 매끄러워야 합니다.

다음 두 조건이 서면, actor를 고쳐도 entropy를 더한 action-value가 줄지 않습니다.

- $q$가 옛 policy의 정확한 action-value입니다.
- 새 policy가 다루는 policy이고, 모든 state에서 분포의 값을 옛 policy보다 작지 않게 합니다.

두 조건이 선다고 합니다. 그러면 새 policy의 평가 연산을 옛 action-value에 한 결과는 옛 action-value보다 작지 않습니다.

두 조건 아래에서 새 policy의 평가 연산을 되풀이하면, 새 policy의 action-value도 옛 action-value보다 작지 않습니다. 평가 연산은 $q$를 키우면 결과도 커지고, Theorem 3에 따라 수축하기 때문입니다. Haarnoja 등은 같은 결과를 action이 몇 개뿐인 경우에 보였습니다.

이 절의 고침은 critic의 근사로, 모음에서 뽑은 state에서만, 기울기를 몇 걸음 옮기는 일입니다. 그래서 이 조건을 채우지 못합니다. actor를 고친 뒤 action-value가 실제로 줄 수도 있습니다.

## 6. SAC

4절의 critic과 5절의 actor를 번갈아 고치면 SAC의 뼈대가 됩니다. SAC는 여기에 장치 둘을 더합니다. $\alpha$를 고치는 방법과, critic을 둘 두고 그 사본을 두는 방법입니다.

$\alpha$를 정하는 방법은 Haarnoja 등이 낸 두 판 가운데 뒤의 판에 있습니다. $\alpha$를 미리 정하지 않습니다. 대신 겪은 일의 모음에서 뽑은 state들에서, 지금 policy의 entropy의 평균을 잽니다. 이 평균이 미리 정한 기준 entropy보다 작으면 $\alpha$를 키우고, 크면 줄입니다.

이 방법은 다른 문제에서 끌어낸 것입니다. 할인하지 않은 유한한 수의 reward의 합을, 조건 아래 크게 하는 문제입니다. 그 조건은 결정 시각마다의 entropy의 평균이 기준 entropy 이상이라는 것입니다.

논문은 이 문제를 결정 시각마다 다른 policy와 $\alpha$로 뒤에서부터 풉니다. 그다음 시각에 따른 차이를 버려, 한 policy로 근사합니다. 이 문서는 $\alpha$를 고치는 이 방법을, 그 근사와 함께 빌려 씁니다. 다만 SAC의 표본값은 $\gamma$로 할인하므로, 이 문제와 똑같지는 않습니다.

그래서 $\alpha$를 고치는 SAC가 크게 하려는 것은 3절의 entropy를 더한 return이 아니라, 이런 조건이 붙은 reward의 합에 가깝습니다. 3절의 정리들은 $\alpha$를 고정했을 때의 것입니다.

정해지지 않고 남는 것은 $\alpha$가 아니라 기준 entropy입니다. 기준 entropy의 값은 action을 재는 눈금에 달려 있습니다. 3절의 끝에서 본 대로, 눈금을 바꾸면 entropy가 바뀌기 때문입니다.

범위가 성분마다 위아래 한계를 가진 상자 꼴인 경우를 봅니다. 이때는 흔히 성분마다 $-1$부터 $1$까지로 맞춘 눈금에서, 기준 entropy를 성분의 개수의 음수, 곧 $-2$로 둡니다.

기준 entropy를 정해 두면 policy의 entropy는 그 둘레에 묶입니다. 그래서 policy는 늘 같은 action을 고르는 규칙으로 모이지 않습니다. 또 기준 entropy가 $-2$처럼 음수이면, 초파리가 화면에 있는 간격마다 표본값의 평균에 대략 $-2\alpha$가 들어갑니다. 그래서 3절의 끝에서 본 대로, 초파리를 빨리 놓치는 쪽을 낫게 세는 일이 실제로 생길 수 있습니다.

표본값은 지금 고치고 있는 critic 자신으로 만들므로, critic을 고칠 때마다 맞추려는 쪽도 함께 움직입니다. 그래서 표본값은 critic의 사본으로 만들고, 사본은 critic 쪽으로 조금씩만 옮깁니다.

또 SAC는 critic을 둘 두고 사본도 하나씩 둡니다. 표본값을 만들 때는 두 사본의 값 가운데 작은 쪽을, actor를 고칠 때는 두 critic의 값 가운데 작은 쪽을 씁니다. actor는 $q$가 큰 action 쪽으로 갑니다. 그래서 critic이 어떤 action의 값을 실제보다 크게 잘못 배우면, actor가 그쪽으로 끌려갑니다.

작은 쪽을 쓰는 것은 이 치우침을 줄이려는 것입니다. 논문은 치우침을 Hasselt의 결과로 들고, 방법은 Fujimoto 등에게서 가져왔다고 밝힙니다.

**Definition 3 — Soft Actor-Critic**

다음 다섯 일을 되풀이하는 방법을 Soft Actor-Critic, 줄여서 SAC라 합니다.

1. 결정 시각마다 actor로 action을 뽑아 한 간격을 겪고, $s$, $a$, $r$, $s'$을 겪은 일의 모음에 넣습니다. 초파리를 놓치면 정해 둔 규칙으로 다시 시작합니다.
2. 모음에서 겪은 일을 뽑아, 두 사본 가운데 작은 값으로 표본값을 만들고 그쪽으로 두 critic을 고칩니다.
3. 같은 일들의 $s$에서, 두 critic 가운데 작은 값을 $q$로 두고 분포의 값을 키우도록 actor의 $\theta_\pi$를 고칩니다.
4. 같은 일들의 $s$에서 잰 지금 policy의 entropy의 평균을 기준 entropy와 견주어 $\alpha$를 고칩니다.
5. 두 사본을 각자의 critic 쪽으로 조금 옮깁니다.

![그림 7. SAC가 한 번 도는 차례](figures/04-fig07-sac-loop.svg)

> 그림 7. 상자는 차례로 겪은 일의 모음, critic, actor, 세계이고, 화살은 한 번 도는 차례입니다. 겪은 일로 critic을 고치고, 그 $q$로 actor를 고치고, 고친 actor로 다음 간격을 겪습니다.

이 정의는 Haarnoja 등이 낸 두 판 가운데 뒤의 것입니다. 앞의 판은 $\alpha$를 고정하고, value를 적는 신경망과 그 사본을 따로 두었습니다.

SAC가 모인다는 보장은 없습니다. Haarnoja 등이 보인 것은 다른 되풀이의 수렴입니다.

그 수렴은 action이 몇 개뿐이고 $\alpha$가 고정일 때의 것입니다. 그 되풀이는 평가를 끝까지 하는 일과 policy를 정확히 고치는 일을 번갈아 합니다. 그러면 actor가 나타낼 수 있는 꼴로 미리 정한 policy의 모임 안에서, 가장 좋은 policy로 모인다는 것입니다.

논문은 SAC를 이 되풀이의 실용적인 근사라고 부릅니다. 논문은 SAC 자체의 수렴을 보이지 않았습니다. 두 critic과 사본은 이 보장을 되찾는 장치가 아닙니다. 두 critic은 값이 크게 잡히는 치우침을 줄이고, 사본은 맞추려는 쪽이 함께 움직이는 것을 늦춥니다.

막힘마다 SAC가 내는 답을 모으면 다음과 같습니다.

| 막힘 | SAC의 답 | 자리 |
|---|---|---|
| 전이와 reward function을 모름 | 겪은 $s$, $a$, $r$, $s'$으로 표본값을 만듦 | 4절 |
| 겪지 않은 쌍이 거의 전부 | critic을 신경망으로 두어, 겪은 일이 둘레로 번짐 | 4절 |
| sup을 매번 풀어야 함 | 가장 좋은 분포가 $\pi_q$로 정해지고, actor가 분모 없이 그쪽으로 다가감 | 3절, 5절 |
| sup을 따르면 탐색이 없음 | entropy를 더해, 확률로 뽑는 policy가 목표에서 나옴 | 3절 |

## 7. 교재와의 대응

수업의 자리는 강의 자료 PDF의 쪽으로 적었습니다.

| 교재 | 이 문서 |
|---|---|
| DP는 모델을 알고 full backup으로, RL은 모델 없이 sample backup으로 Bellman 식을 풂. Lecture 4의 3쪽 | 2절의 첫째 막힘과 4절의 표본값 |
| Sarsa는 Bellman expectation equation의 표본으로, Q-learning은 Bellman optimality equation의 표본으로 배움. Lecture 4의 14쪽 | 4절의 표본값은 Sarsa처럼 expectation 쪽의 표본 |
| $\epsilon$-greedy policy는 모든 action에 $0$보다 큰 확률을 줌. Lecture 4의 9쪽 | $\pi_q$는 넓이가 $0$보다 큰 어느 구역에도 $0$보다 큰 확률을 줌 |
| GLIE는 모든 쌍을 끝없이 겪으면서 greedy policy로 모이는 것. Lecture 4의 10쪽 | 4절의 모이는 조건. 기준 entropy로 $\alpha$를 맞추면 entropy가 기준 entropy 둘레에 묶여, policy가 greedy로 모이지 않음 |
| DQN은 action이 유한할 때 가장 좋은 action을 한 번의 계산으로 찾음. Lecture 7의 7쪽 | 2절의 셋째 막힘 |
| Experience replay. Lecture 7의 10쪽 | 4절의 겪은 일의 모음 |
| Target network. Lecture 7의 11쪽 | 6절의 사본 |
| Policy Gradient Theorem. Lecture 8의 12쪽 | 5절과 다른 길로 actor의 기울기를 냄 |
| Actor-Critic의 critic network와 actor network. Lecture 9의 6쪽 | critic의 $\theta_q$와 actor의 $\theta_\pi$ |
| KL divergence. Lecture 10의 9쪽 | 3절의 나눔 |
| 고수준 라이브러리의 SAC. Lecture 7의 3쪽 | 6절의 SAC |

수업은 Lecture 4의 14쪽에서 옮기는 비율을 $\alpha$로 적습니다. 이 문서의 $\alpha$는 entropy의 무게이고, 옮기는 비율에는 기호를 두지 않습니다.

policy가 $\pi_q$이면, $a'$에 걸친 표본값의 괄호의 평균은 Theorem 1의 최댓값입니다. 학습 중에 고치지 않는 $\alpha$를 작게 잡으면, $q(s',\cdot)$가 3절의 극한의 조건을 갖출 때 이 평균은 $q(s',\cdot)$의 sup에 가까워집니다. 그래서 표본값의 평균은 수업의 Q-learning이 쓰는 값에 가까워집니다.

$$R_{t+1}+\gamma\max_{a}Q(S_{t+1},a)$$

## 8. 정리

| 개념 | 원인 | 성격 |
|---|---|---|
| 전제 5. agent는 전이와 reward function을 모름 | 이 문서가 둠. 03이 두 값을 정하지 않아 어긋나지 않음 | 가정 |
| 막힘 셋 | 전제 5, 03의 state와 action이 이어진 값, 03의 Bellman 연산의 sup | 도출 |
| entropy를 $\alpha$배로 더함 | 분포를 고르는 것만으로는 셋째 막힘이 풀리지 않음 | 선택 |
| 밀도가 없는 분포의 entropy를 $-\infty$로 둠 | 넓이 위로 퍼지지 않은 몫이 있는 분포를 가장 덜 퍼졌다고 셈 | 선택 |
| action의 범위의 넓이가 유한함 | entropy와 분모의 적분이 유한해야 함. 03이 남긴 선택 | 선택 |
| KL divergence가 $0$ 이상임과 밀도가 없을 때의 값 | 확률론 | 빌림 |
| $\pi_q$가 가장 좋은 분포임 | KL divergence로 나눔 | 도출 |
| 가장 큰 entropy가 $\log\lvert\mathcal A\rvert$임 | Theorem 1에서 $q$가 $0$인 경우 | 도출 |
| $\alpha$가 작을 때의 극한 | Theorem 1의 최댓값을 위아래로 막음. $q(s,\cdot)$가 이어지고 범위의 점 둘레에 넓이가 있음 | 도출 |
| 다루는 policy로 한정함 | value가 유한해야 함 | 선택. 잃는 것이 없음은 도출 |
| $s_{\mathrm{end}}$와 첫 결정에서 entropy를 세지 않음 | $s_{\mathrm{end}}$에서는 무엇을 골라도 같음. action-value는 첫 action을 이미 고름 | 선택 |
| 쌍을 받는 random variable, 확률이 $0$인 event의 조건부 평균, 평균과 무한한 합의 순서 | 확률론의 정의와 결과 | 빌림 |
| Entropy를 더한 value와 action-value | 03의 return에 entropy의 항을 더함 | definition |
| Entropy를 더한 Bellman expectation equation | return을 나눔과 03의 Theorem 1 | 도출 |
| 평가 연산과 entropy를 더한 Bellman 연산의 수축 | 확률의 평균과 Theorem 1의 최댓값의 성질 | 도출 |
| 전이, reward function, policy의 밀도가 가측임 | 측도론의 조건에 필요함 | 가정 |
| 두 연산의 고정점 | Banach의 고정점 정리와 측도론의 조건 | 빌림 |
| Entropy를 더한 optimal value | 03의 9절처럼 policy에 걸친 상한 | definition |
| Entropy를 더한 Bellman optimality equation | 고정점, Theorem 1, 두 연산의 비교 | 도출 |
| 다루는 policy 밖의 policy가 낫지 않음 | 같은 비교. value를 entropy의 평균으로 다시 적음 | 도출. $-\infty$를 허락한 평균의 정의는 빌림 |
| $\alpha$가 작을 때 두 최적이 가까워짐 | 할인한 entropy의 합의 위아래 한계 | 도출. 03의 $v_*$와 같은지는 보이지 않음 |
| 미래를 보지 않는 규칙에서도 전이와 reward function이 섬 | 전제 2부터 4를 그렇게 읽음. 전제 5 | 가정 |
| 표본값의 평균 | 03의 Definition 4와 reward function, 위의 가정 | 도출 |
| 표에서의 수렴 | 수축하는 연산을 표본으로 되풀이함 | 빌림 |
| 다시 시작하는 규칙을 둠 | $s_{\mathrm{end}}$에 머물면 새로 겪는 일이 없음 | 선택 |
| critic과 actor를 신경망으로 둠 | 둘째 막힘, 그리고 $\pi_q$를 매번 계산할 수 없음 | 선택 |
| 차이의 제곱을 줄이고 표본값 쪽의 기울기를 끊음 | 조건부 평균이 제곱의 평균을 가장 작게 함 | 선택 |
| 근사에서 보장이 없음 | 가까운 함수로 바꾸는 일이 차이를 늘릴 수 있음 | 빌림 |
| 겪은 일을 다시 씀 | 표본값의 평균에 고른 규칙이 들어 있지 않음. 다시 쓸 때 Theorem 5의 조건은 맞지 않을 수 있음 | 선택 |
| actor가 $\pi_q$에 다가감 | Theorem 1의 나눔 | 도출 |
| 잡음을 뽑아 함수에 넣어 기울기를 냄 | $\theta_\pi$가 바뀌어도 잡음의 분포가 그대로임 | 선택. 어림이 맞다는 것은 빌림 |
| actor를 고쳐도 action-value가 줄지 않음 | 조건 둘과 평가 연산의 단조성, 수축 | 도출 |
| $\alpha$를 기준 entropy에 맞춰 고침 | 유한한 수의 reward의 합에 조건을 붙인 문제와 그 근사. Haarnoja 등의 뒤의 판 | 빌림 |
| 두 critic과 사본 | 값이 크게 잡히는 치우침, 함께 움직이는 표본값 | 선택 |
| Soft Actor-Critic | critic과 actor의 고침에 $\alpha$와 사본의 고침을 더함 | definition |

정해지지 않고 남는 것은 다섯 가지입니다. 이 문서는 값을 정하지 않고, 무엇을 고르는 선택인지만 밝힙니다.

- action, 곧 각가속도의 범위의 값과 모양. 넓이가 유한하다는 것만 정했습니다.
- 기준 entropy와 그 눈금. 성분마다 $-1$부터 $1$까지로 맞춘 눈금이면 흔히 $-2$를 씁니다.
- 초파리를 놓친 뒤 다시 시작하는 규칙
- actor의 꼴, 신경망의 크기, 옮기는 비율, 사본을 옮기는 비율, 겪은 일의 모음의 크기
- 03에서 남은 것. 결정 간격 $\Delta$의 값, 각속도에 한계를 둘지와 그 값, pitch의 한계에서의 규칙, 초파리의 성질, reward가 세는 목표, $\gamma$의 값
