"""04-camera-sac.md의 그림 일곱 장을 만든다.

    python MDP/04/figures/make_figures_04.py            # SVG 일곱 장을 이 폴더에 쓴다
    python MDP/04/figures/make_figures_04.py --png DIR  # 확인용 PNG도 DIR에 쓴다

그림의 내용과 값은 MDP/04/04-figures.md를 따른다. 설정, 색, timeline, bezier, arrow는 make_figures.py의 것을 쓴다.
지침 4절의 검산 값을 먼저 확인하고, 하나라도 어긋나면 그림을 하나도 저장하지 않고 멈춘다.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "01" / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402

import make_figures as base  # noqa: E402
from make_figures import BLUE, FS, GRAY, HI, INK, SOFT, arrow, bezier, timeline  # noqa: E402

AXIS = dict(color=INK, lw=1.0)                                 # 축과 밑선
BOLD = dict(color=BLUE, lw=2.5)                                # 강조색 2.5pt 곡선
GRAY2 = dict(color=GRAY, lw=2.0)                               # 회색 2pt 곡선
Q_LINE = dict(color=GRAY, lw=1.5, linestyle="--")              # q(s,·)
SUP_LINE = dict(color=INK, lw=1.2, linestyle="--")             # 그림 3의 03의 sup
MEAN_LINE = dict(color=GRAY, lw=1.0, linestyle="--")           # 그림 4의 평균
UNSEEN = dict(color=GRAY, lw=1.0, linestyle="--", alpha=0.5)   # 그림 1에서 겪지 않은 갈래
FILL = 0.12                                                    # 그림 3의 회색 바탕, 그림 6의 두 바탕


# ---------- 그림용 값: 지침 4절과 5절 ----------

# 그림 1: 다섯 갈래의 끝 세로와 확률. 오른쪽 칸은 가로로 300 옮기고, 끝이 115인 갈래만 겪는다.
F1_ENDS = (80.0, 115.0, 150.0, 185.0, 220.0)
F1_P = (0.1, 0.2, 0.4, 0.2, 0.1)
F1_TIMES = (80.0, 290.0)
F1_START = (80.0, 150.0)
F1_SHIFT = 300.0
F1_SEEN = 115.0


def f1_path(y, dx=0.0):
    """갈래 하나. M80 150 C 150 150, 220 y, 290 y를 가로로 dx 옮긴 것."""
    return f"M{80 + dx:g} 150 C {150 + dx:g} 150, {220 + dx:g} {y:g}, {290 + dx:g} {y:g}"


# 그림 2: 세 action의 실제 값과 처음 값. 칸마다 (밑선의 가로 시작과 끝, 막대의 가로 시작 셋, 막대 셋의 (색, 값))
F2_TRUE = (0.9, 1.3, 0.6)
F2_INIT = 0.2
F2_BAR_W = 40.0
F2_PANELS = (((70.0, 290.0), (90.0, 160.0, 230.0), ((GRAY, 0.2), (BLUE, 1.3), (GRAY, 0.2))),
             ((390.0, 610.0), (410.0, 480.0, 550.0), ((BLUE, 0.9), (BLUE, 1.3), (BLUE, 0.6))))
F2_TOUCH = (1, 3)   # 지침의 '점선에 닿는 막대의 수'


def f2_y(v):
    return 200.0 - 100.0 * v


def f2_touching(bars):
    """점선(실제 값의 높이)에 닿는 막대의 수."""
    return sum(abs(v - q) <= 1e-12 for (_, v), q in zip(bars, F2_TRUE))


# 그림 3과 6: action의 가로 좌표, action-value, 밀도의 세로 좌표
F3_ALPHAS = (0.1, 0.5)
F3_PEAK = 0.2
F3_SUP_X = 394.0
A_GRID = np.linspace(-1.0, 1.0, 401)         # 곡선을 그리는 action
A_FINE = np.linspace(-1.0, 1.0, 200001)      # 가장 큰 곳을 찾는 action
GL_A, GL_W = np.polynomial.legendre.leggauss(400)


def a_x(a):
    return 70.0 + 270.0 * (np.asarray(a, float) + 1.0)


def q_of(a):
    """q(a) = 1 − 0.5(a − 0.2)²."""
    return 1.0 - 0.5 * (np.asarray(a, float) - 0.2) ** 2


def q_y(q):
    return 230.0 - 140.0 * np.asarray(q, float)


def density_y(p):
    return 230.0 - 80.0 * np.asarray(p, float)


def integrate(f):
    """[-1, 1]에서 f의 적분. Gauss-Legendre 400점."""
    return float(np.sum(GL_W * f(GL_A)))


def simpson(ys, xs):
    """같은 간격의 점에서 Simpson 공식으로 잰 적분. 점의 수는 홀수."""
    h = (xs[-1] - xs[0]) / (len(xs) - 1)
    return float(h / 3.0 * (ys[0] + ys[-1] + 4.0 * ys[1:-1:2].sum() + 2.0 * ys[2:-1:2].sum()))


def pi_q(a, alpha):
    """π_q(a) = e^{q(a)/α} / ∫_{-1}^{1} e^{q(b)/α} db."""
    z = integrate(lambda b: np.exp(q_of(b) / alpha))
    return np.exp(q_of(a) / alpha) / z


def entropy(p):
    return -integrate(lambda a: p(a) * np.log(p(a)))


# 그림 4: k번째로 겪고 만든 표본값은 1 + ε_k
F4_EPS = (-0.48, 0.35, -0.20, 0.52, -0.38, 0.10, 0.44, -0.55, 0.18, -0.12,
          0.40, -0.30, 0.25, -0.45, 0.08, 0.30, -0.22, 0.15, -0.35, 0.20)


def f4_x(k):
    return 80.0 + 26.0 * np.asarray(k, float)


def f4_y(v):
    return 250.0 - 120.0 * np.asarray(v, float)


def f4_samples():
    return [1.0 + e for e in F4_EPS]


def f4_q():
    """k = 0에서 0이고, k번째 표본값을 받으면 그 값과의 차이의 1/(k+1)만큼 옮긴다. 스물한 값."""
    q = [0.0]
    for k, x in enumerate(f4_samples(), start=1):
        q.append(q[-1] + (x - q[-1]) / (k + 1))
    return q


# 그림 5: 겪은 state(한 줄로 줄인 값)와 그 값
F5_PTS = ((0.06, 0.80), (0.21, 1.05), (0.33, 0.90), (0.52, 0.60), (0.67, 1.00), (0.83, 0.75))


def f5_left_x(xs):
    return 70.0 + 230.0 * np.asarray(xs, float)


def f5_right_x(xs):
    return 380.0 + 240.0 * np.asarray(xs, float)


def f5_y(v):
    return 200.0 - 100.0 * np.asarray(v, float)


def natural_spline(pts):
    """점들을 지나는 natural cubic spline(양 끝의 이계도함수가 0). (값의 함수, 기울기의 함수, 마디의 이계도함수)."""
    x = np.array([p[0] for p in pts], float)
    y = np.array([p[1] for p in pts], float)
    n = len(x) - 1
    h = np.diff(x)
    mat = np.zeros((n - 1, n - 1))
    rhs = np.zeros(n - 1)
    for i in range(1, n):
        r = i - 1
        if r > 0:
            mat[r, r - 1] = h[i - 1]
        mat[r, r] = 2.0 * (h[i - 1] + h[i])
        if r < n - 2:
            mat[r, r + 1] = h[i]
        rhs[r] = 6.0 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.concatenate([[0.0], np.linalg.solve(mat, rhs), [0.0]])

    def piece(t, i):
        t = np.asarray(t, float)
        return t, x[i], x[i + 1], h[i], m[i], m[i + 1], y[i], y[i + 1]

    def value(t, i=None):
        if i is None:
            i = np.clip(np.searchsorted(x, t, side="right") - 1, 0, n - 1)
        t, x0, x1, hh, m0, m1, y0, y1 = piece(t, i)
        return (m0 * (x1 - t) ** 3 / (6 * hh) + m1 * (t - x0) ** 3 / (6 * hh)
                + (y0 / hh - m0 * hh / 6) * (x1 - t) + (y1 / hh - m1 * hh / 6) * (t - x0))

    def slope(t, i):
        t, x0, x1, hh, m0, m1, y0, y1 = piece(t, i)
        return (-m0 * (x1 - t) ** 2 / (2 * hh) + m1 * (t - x0) ** 2 / (2 * hh)
                - (y0 / hh - m0 * hh / 6) + (y1 / hh - m1 * hh / 6))

    return value, slope, m


# 그림 6: actor는 [-1, 1]에서 다시 맞춘 정규분포. 지금의 actor와 고친 actor의 평균, 둘의 표준편차
F6_MEANS = (-0.3, -0.05)
F6_SD = 0.25
F6_ALPHA = 0.1
F6_ARROW = (259.0, 322.0, 78.0)   # 화살의 가로 시작, 가로 끝, 세로


def normal_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def actor(a, mean, sd=F6_SD):
    a = np.asarray(a, float)
    mass = normal_cdf((1.0 - mean) / sd) - normal_cdf((-1.0 - mean) / sd)
    return np.exp(-0.5 * ((a - mean) / sd) ** 2) / (sd * math.sqrt(2.0 * math.pi) * mass)


def kl(p, q):
    """KL(p ‖ q) = ∫ p log(p/q)."""
    return integrate(lambda a: p(a) * np.log(p(a) / q(a)))


# 그림 7: 상자 넷 (가로 시작, 폭, 위 줄, 아래 줄, 강조하는지)과 꺾은 화살
F7_TOP, F7_H, F7_R = 50.0, 56.0, 8.0
F7_BOXES = ((40.0, 140.0, "겪은 일의 모음", r"$s,\ a,\ r,\ s'$", False),
            (210.0, 120.0, "critic", r"$\theta_q$", True),
            (360.0, 120.0, "actor", r"$\theta_\pi$", True),
            (510.0, 130.0, "세계", "한 간격", False))
F7_ROW = 78.0
F7_LOOP = ((575.0, 106.0), (575.0, 150.0), (110.0, 150.0), (110.0, 112.0))
F7_LOOP_LABEL = (342.0, 170.0)


# ---------- 검산: 지침 4절 ----------

def checks():
    """(그림, 무엇, 계산한 값, 맞는지)의 목록. 소수는 넷째 자리까지 맞으면 된다."""
    rows = []

    def four(fig, what, got, want):
        rows.append((fig, what, round(float(got), 6), round(float(got), 4) == round(float(want), 4)))

    def near(fig, what, got, want, tol):
        rows.append((fig, what, got, abs(got - want) <= tol))

    def same(fig, what, got, want):
        rows.append((fig, what, got, got == want))

    near("그림 1", "다섯 갈래의 확률의 합", sum(F1_P), 1.0, 1e-12)
    same("그림 2", "점선에 닿는 막대의 수(왼쪽, 오른쪽)",
         tuple(f2_touching(bars) for _, _, bars in F2_PANELS), F2_TOUCH)
    for alpha in F3_ALPHAS:
        p = pi_q(A_GRID, alpha)
        four("그림 3", f"α={alpha:g} 분포의 적분", simpson(p, A_GRID), 1.0)
        four("그림 3", f"α={alpha:g} 분포가 가장 큰 action", A_FINE[np.argmax(pi_q(A_FINE, alpha))], F3_PEAK)
    four("그림 3", "α=0.1 가장 큰 밀도", pi_q(F3_PEAK, 0.1), 1.2689)
    four("그림 3", "α=0.5 가장 큰 밀도", pi_q(F3_PEAK, 0.5), 0.6829)
    ent = {alpha: entropy(lambda a, al=alpha: pi_q(a, al)) for alpha in F3_ALPHAS}
    four("그림 3", "α=0.1 entropy", ent[0.1], 0.2406)
    four("그림 3", "α=0.5 entropy", ent[0.5], 0.6404)
    four("그림 3", "log 2", math.log(2.0), 0.6931)
    same("그림 3", "두 entropy가 log 2 이하", all(h <= math.log(2.0) for h in ent.values()), True)
    q20 = f4_q()[-1]
    four("그림 4", "스무 번 겪은 뒤의 q(s,a)", q20, 0.948571)
    near("그림 4", "표본값 스물의 합을 21로 나눈 값과의 차", q20 - sum(f4_samples()) / 21.0, 0.0, 1e-12)
    value, _, _ = natural_spline(F5_PTS)
    errs = [abs(float(value(x)) - v) for x, v in F5_PTS]
    rows.append(("그림 5", "오른쪽 곡선과 여섯 점의 가장 큰 오차", max(errs), all(e <= 1e-9 for e in errs)))
    target = lambda a: pi_q(a, F6_ALPHA)  # noqa: E731
    for name, mean, want in (("지금의 actor", F6_MEANS[0], 1.2885), ("고친 actor", F6_MEANS[1], 0.3544)):
        four("그림 6", f"{name}와 π_q의 KL divergence, α={F6_ALPHA:g}", kl(lambda a, m=mean: actor(a, m), target), want)
    return rows


def consistency():
    """지침 5절이 적은 좌표가 값과 맞는지. 어긋나면 그림이 값과 다르게 그려진다."""
    rows = []

    def near(fig, what, got, want, tol=1e-9):
        g, w = np.ravel(np.asarray(got, float)), np.ravel(np.asarray(want, float))
        ok = len(g) == len(w) and bool(np.all(np.abs(g - w) <= tol))
        rows.append((fig, what, np.round(g, 4).tolist(), ok))

    for dx, side in ((0.0, "왼쪽"), (F1_SHIFT, "오른쪽")):
        verts = [bezier(f1_path(y, dx)).vertices for y in F1_ENDS]
        near("그림 1", f"{side} 칸 갈래의 출발점", [v[0] for v in verts], [(F1_START[0] + dx, F1_START[1])] * 5)
        near("그림 1", f"{side} 칸 갈래의 끝", [v[-1] for v in verts], [(F1_TIMES[1] + dx, y) for y in F1_ENDS])
    for (x0, x1), starts, bars in F2_PANELS:
        near("그림 2", f"가로 {x0:g}의 칸: 강조색 막대는 실제 값, 회색 막대는 처음 값",
             [v for _, v in bars], [q if c == BLUE else F2_INIT for (c, _), q in zip(bars, F2_TRUE)])
        rows.append(("그림 2", f"가로 {x0:g}의 칸: 막대가 밑선 안", [starts[0], starts[-1] + F2_BAR_W],
                     x0 <= starts[0] and starts[-1] + F2_BAR_W <= x1))
    near("그림 3", "action −1, 0.2, 1의 가로", a_x([-1.0, F3_PEAK, 1.0]), [70.0, F3_SUP_X, 610.0])
    _, slope, m = natural_spline(F5_PTS)
    xs = [p[0] for p in F5_PTS]
    near("그림 5", "안쪽 마디 넷에서 양쪽 기울기의 차", [slope(xs[i], i - 1) - slope(xs[i], i) for i in range(1, 5)],
         [0.0] * 4)
    near("그림 5", "양 끝의 이계도함수", [m[0], m[-1]], [0.0, 0.0])
    for mean in F6_MEANS:
        near("그림 6", f"평균 {mean:g}인 actor의 적분", simpson(actor(A_GRID, mean), A_GRID), 1.0, 1e-6)
    x0, x1, _ = F6_ARROW
    lo, hi = a_x(F6_MEANS[0]), a_x(F6_MEANS[1])
    near("그림 6", "화살의 시작은 지금의 평균", x0, lo)
    rows.append(("그림 6", "화살의 끝은 지금의 평균과 고친 평균 사이", [x1, round(float(hi), 4)], lo < x1 <= hi))
    bx, bw = F7_BOXES[-1][:2]
    near("그림 7", "꺾은 화살의 시작은 상자 4의 아래 가운데", F7_LOOP[0], (bx + bw / 2, F7_TOP + F7_H))
    near("그림 7", "꺾은 화살이 올라가는 가로는 상자 1의 가운데", F7_LOOP[-1][0], F7_BOXES[0][0] + F7_BOXES[0][1] / 2)
    rows.append(("그림 7", "꺾은 화살의 끝은 상자 1의 아래", F7_LOOP[-1][1], F7_LOOP[-1][1] > F7_TOP + F7_H))
    near("그림 7", "r, s'의 가로는 꺾은 화살의 가로 구간 가운데", F7_LOOP_LABEL[0],
         (F7_LOOP[1][0] + F7_LOOP[2][0]) / 2, 0.5)
    near("그림 7", "화살의 세로는 상자의 가운데", F7_ROW, F7_TOP + F7_H / 2)
    return rows


def verify() -> None:
    rows = checks() + consistency()
    for fig, what, got, ok in rows:
        print(f"{'통과' if ok else '실패'}  {fig:<5} {what}: {got}")
    bad = [r for r in rows if not r[3]]
    if bad:
        sys.exit(f"검산 실패 {len(bad)}건. 그림을 저장하지 않고 멈춘다.")


# ---------- 공용: 그리기 ----------

def line(ax, xs, ys, style, z=3):
    ax.plot(xs, ys, zorder=z, solid_capstyle="butt", **style)


def label(ax, x, y, text, ha="center", plus=0, va="center", color=INK, z=6):
    ax.text(x, y, text, ha=ha, va=va, fontsize=FS + plus, color=color, zorder=z)


SAMPLE, TEXT_GAP, ITEM_GAP = 30.0, 8.0, 30.0   # 범례 표본의 폭, 표본에서 글자까지, 항목 사이


def text_width(ax, text):
    t = ax.text(0, 0, text, fontsize=FS)
    bb = t.get_window_extent(ax.figure.canvas.get_renderer())
    t.remove()
    inv = ax.transData.inverted()
    return float(inv.transform((bb.x1, 0))[0] - inv.transform((bb.x0, 0))[0])


def legend_row(ax, y, items):
    """그림 아래 한 줄의 범례. items는 (표본을 그리는 함수, 명사구)이고, 줄 전체를 가로 가운데에 맞춘다."""
    widths = [text_width(ax, text) for _, text in items]
    total = sum(SAMPLE + TEXT_GAP + w for w in widths) + ITEM_GAP * (len(items) - 1)
    x = 340.0 - total / 2
    for (draw, text), w in zip(items, widths):
        draw(ax, x, y)
        label(ax, x + SAMPLE + TEXT_GAP, y, text, ha="left")
        x += SAMPLE + TEXT_GAP + w + ITEM_GAP


def s_line(style):
    return lambda ax, x, y: line(ax, [x, x + SAMPLE], [y, y], style)


def s_vline(style):
    return lambda ax, x, y: line(ax, [x + SAMPLE / 2] * 2, [y - 8, y + 8], style)


def s_dot(color, size):
    return lambda ax, x, y: ax.plot([x + SAMPLE / 2], [y], "o", color=color, markersize=size, zorder=5)


def s_box(**kw):
    return lambda ax, x, y: ax.add_patch(Rectangle((x, y - 6), SAMPLE, 12, zorder=3, **kw))


def density(ax, ps, curve, fill_color, fill_alpha, z):
    """밀도 곡선과 그 아래 바탕. 밀도가 0에 가까운 곳에서 굵은 선이 밑선 아래로 비어져 나오지 않게 밑선에서 자른다."""
    xs, ys = a_x(A_GRID), density_y(ps)
    above = Rectangle((0.0, 0.0), 680.0, 230.0, transform=ax.transData)
    fill = ax.fill_between(xs, ys, 230.0, color=fill_color, alpha=fill_alpha, linewidth=0, zorder=z - 2)
    (curve_line,) = ax.plot(xs, ys, zorder=z, solid_capstyle="butt", **curve)
    for artist in (fill, curve_line):
        artist.set_clip_path(above)


def action_axis(ax):
    """그림 3과 6의 밑선, 양 끝 아래의 −1과 1, 밑선 오른쪽 끝 바로 옆의 action."""
    line(ax, [70, 610], [230, 230], AXIS, z=4)
    label(ax, 70, 246, "$-1$")
    label(ax, 610, 246, "$1$")
    label(ax, 618, 230, "action", ha="left")


# ---------- 그림 1 ~ 7 ----------

def fig01():
    left = [(f1_path(y), dict(color=BLUE, lw=1.0 + 6.0 * p)) for y, p in zip(F1_ENDS, F1_P)]
    unseen = [(f1_path(y, F1_SHIFT), UNSEEN) for y in F1_ENDS if y != F1_SEEN]
    return timeline(
        285,
        titles=[(185, 40, "Bellman 연산이 쓰는 것"), (485, 40, "agent가 겪는 것")],
        vlines=[(x + dx, 60, 240, name, 262, False) for dx in (0.0, F1_SHIFT)
                for x, name in zip(F1_TIMES, (r"$n\Delta$", r"$(n+1)\Delta$"))],
        curves=left + unseen + [(f1_path(F1_SEEN, F1_SHIFT), HI)],
        dots=[(F1_TIMES[1], y, "hi") for y in F1_ENDS]
        + [(F1_START[0] + dx, F1_START[1], "hi") for dx in (0.0, F1_SHIFT)]
        + [(F1_TIMES[1] + F1_SHIFT, F1_SEEN, "point")],
        texts=[(F1_START[0] + dx - 12, F1_START[1], r"$s,\ a$", "right", 3) for dx in (0.0, F1_SHIFT)]
        + [(F1_TIMES[1] + F1_SHIFT + 14, F1_SEEN, r"$r,\ s'$", "left", 3)],
    )


def fig02():
    fig = timeline(300, titles=[(180, 50, "늘 같은 action"), (500, 50, "확률로 뽑음")])
    ax = fig.axes[0]
    for (x0, x1), starts, bars in F2_PANELS:
        for i, (bx, (color, v), qs) in enumerate(zip(starts, bars, F2_TRUE)):
            ax.add_patch(Rectangle((bx, f2_y(v)), F2_BAR_W, 200.0 - f2_y(v), facecolor=color,
                                   edgecolor="none", zorder=1))
            ax.add_patch(Rectangle((bx, f2_y(qs)), F2_BAR_W, 200.0 - f2_y(qs), facecolor="none",
                                   edgecolor=INK, lw=1.0, linestyle="--", zorder=3))
            label(ax, bx + F2_BAR_W / 2, 222, f"$a_{i + 1}$", plus=2)
        line(ax, [x0, x1], [200, 200], AXIS, z=4)
    legend_row(ax, 270, [(s_box(facecolor=BLUE, edgecolor="none"), "겪어서 배운 값"),
                         (s_box(facecolor=GRAY, edgecolor="none"), "처음 값에 머문 값"),
                         (s_box(facecolor="none", edgecolor=INK, lw=1.0, linestyle="--"), "실제 값")])
    return fig


def fig03():
    fig = timeline(290)
    ax = fig.axes[0]
    density(ax, pi_q(A_GRID, 0.5), GRAY2, GRAY, FILL, z=3)
    density(ax, pi_q(A_GRID, 0.1), BOLD, BLUE, SOFT, z=4)
    line(ax, a_x(A_GRID), q_y(q_of(A_GRID)), Q_LINE, z=5)
    line(ax, [F3_SUP_X] * 2, [60, 230], SUP_LINE, z=5)
    action_axis(ax)
    legend_row(ax, 274, [(s_line(Q_LINE), r"$q(s,\cdot)$"), (s_line(BOLD), r"$\alpha=0.1$"),
                         (s_line(GRAY2), r"$\alpha=0.5$"), (s_vline(SUP_LINE), "03의 sup")])
    return fig


def fig04():
    fig = timeline(310)
    ax = fig.axes[0]
    line(ax, [70, 610], [250, 250], AXIS, z=2)
    line(ax, [70, 70], [30, 250], AXIS, z=2)
    label(ax, 610, 266, "겪은 횟수")
    label(ax, 70, 18, "값")
    line(ax, [70, 610], [f4_y(1.0)] * 2, MEAN_LINE, z=1)
    line(ax, f4_x(np.arange(len(F4_EPS) + 1)), f4_y(f4_q()), BOLD, z=3)
    ax.plot(f4_x(np.arange(1, len(F4_EPS) + 1)), f4_y(f4_samples()), "o", color=GRAY, markersize=5.5,
            linestyle="none", zorder=4)
    ax.plot([f4_x(0)], [f4_y(0.0)], "o", color=BLUE, markersize=6.5, zorder=5)
    legend_row(ax, 292, [(s_dot(GRAY, 5.5), "표본값"), (s_line(BOLD), "$q(s,a)$"),
                         (s_line(MEAN_LINE), "평균")])
    return fig


def fig05():
    fig = timeline(250, titles=[(185, 50, "표"), (500, 50, "근사")])
    ax = fig.axes[0]
    xs = np.array([p[0] for p in F5_PTS])
    vs = np.array([p[1] for p in F5_PTS])
    for x0, x1 in ((f5_left_x(0.0), f5_left_x(1.0)), (f5_right_x(0.0), f5_right_x(1.0))):
        line(ax, [x0, x1], [200, 200], AXIS, z=2)
        label(ax, x1, 216, "state")
    for x, v in F5_PTS:   # 왼쪽 칸: 겪은 state마다 밑선에서 그 값까지
        line(ax, [f5_left_x(x)] * 2, [200.0, f5_y(v)], dict(color=BLUE, lw=1.5), z=3)
    value, _, _ = natural_spline(F5_PTS)   # 오른쪽 칸: 여섯 점을 지나는 natural cubic spline
    t = np.linspace(xs[0], xs[-1], 600)
    line(ax, f5_right_x(t), f5_y(value(t)), BOLD, z=3)
    for to_x in (f5_left_x, f5_right_x):
        ax.plot(to_x(xs), f5_y(vs), "o", color=BLUE, markersize=6.5, linestyle="none", zorder=5)
    return fig


def fig06():
    fig = timeline(300)
    ax = fig.axes[0]
    now, new = F6_MEANS
    density(ax, actor(A_GRID, now), GRAY2, GRAY, FILL, z=3)
    density(ax, actor(A_GRID, new), BOLD, BLUE, FILL, z=4)
    line(ax, a_x(A_GRID), q_y(q_of(A_GRID)), Q_LINE, z=5)
    x0, x1, y = F6_ARROW
    arrow(ax, (x0, y), (x1, y), color=INK, lw=1.5, ms=11, z=6)
    action_axis(ax)
    legend_row(ax, 275, [(s_line(Q_LINE), r"$q(s,\cdot)$"), (s_line(GRAY2), "지금의 actor"),
                         (s_line(BOLD), "고친 actor")])
    return fig


def fig07():
    fig = timeline(200)
    ax = fig.axes[0]
    for x, w, top, bottom, hi in F7_BOXES:
        ax.add_patch(FancyBboxPatch((x, F7_TOP), w, F7_H, boxstyle=f"round,pad=0,rounding_size={F7_R:g}",
                                    facecolor=to_rgba(BLUE, SOFT) if hi else "white",
                                    edgecolor=BLUE if hi else INK, lw=1.2 if hi else 1.0, zorder=2))
        label(ax, x + w / 2, F7_TOP + 18, top, plus=1)
        label(ax, x + w / 2, F7_TOP + 39, bottom, plus=2 if bottom.startswith("$") else 0)
    for (xa, wa, *_), (xb, *_) in zip(F7_BOXES, F7_BOXES[1:]):
        arrow(ax, (xa + wa, F7_ROW), (xb, F7_ROW), color=INK, lw=1.0)
    ax.add_patch(FancyArrowPatch(path=MPath(F7_LOOP), arrowstyle="-|>", mutation_scale=9, color=INK,
                                 lw=1.0, zorder=3))
    label(ax, *F7_LOOP_LABEL, r"$r,\ s'$", plus=2)
    return fig


FIGURES = [("04-fig01-one-branch", fig01), ("04-fig02-exploration", fig02), ("04-fig03-pi-q", fig03),
           ("04-fig04-sample-average", fig04), ("04-fig05-table-vs-approx", fig05),
           ("04-fig06-actor", fig06), ("04-fig07-sac-loop", fig07)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", type=Path, default=None, help="확인용 PNG를 쓸 폴더")
    args = ap.parse_args()
    verify()
    base.setup()
    plt.rcParams["svg.hashsalt"] = "04-figures"
    if args.png:
        args.png.mkdir(parents=True, exist_ok=True)
    for name, make in FIGURES:
        fig = make()
        fig.savefig(HERE / f"{name}.svg", metadata={"Date": None})
        if args.png:
            fig.savefig(args.png / f"{name}.png", dpi=100)
        plt.close(fig)
        print("wrote", name)


if __name__ == "__main__":
    main()
