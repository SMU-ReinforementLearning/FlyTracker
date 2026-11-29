"""03-camera-mdp.md의 그림 열네 장을 만든다.

    python MDP/03/figures/make_figures_03.py            # SVG 열네 장을 이 폴더에 쓴다
    python MDP/03/figures/make_figures_03.py --png DIR  # 확인용 PNG도 DIR에 쓴다

그림의 내용과 값은 MDP/03/03-figures.md를 따른다. 설정, 색, 시간선 함수는 make_figures.py의 것을 쓴다.
지침 4절의 검산 값을 먼저 확인하고, 하나라도 어긋나면 그림을 하나도 저장하지 않고 멈춘다.
"""

from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "01" / "figures"))

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

import make_figures as base  # noqa: E402
from make_figures import (BLUE, DASH, FS, GRAY, HI, INK, LO, PLAIN, POINT, SOFT,  # noqa: E402
                          arrow, bezier, timeline)

GRAY2 = dict(color=GRAY, lw=2.0)                         # 회색 2pt
THIN = dict(color=GRAY, lw=0.8, linestyle=(0, (2, 3)))   # 결정 시각의 세로선과 같은 회색 가는 점선
AXIS = dict(color=INK, lw=1.0)                           # 축, 공간을 뜻하는 세로선
STEP = dict(color=BLUE, lw=2.5)                          # 그림 3의 action 계단
IN_LINE = dict(color=BLUE, lw=1.5)                       # 문 안으로 가는 선
OUT_LINE = dict(color=GRAY, lw=1.0, alpha=0.7)           # 문 밖으로 가는 선


# ---------- 그림용 값: 지침 4절과 5절 ----------

DELTA = 1.0  # 결정 간격(초). 모든 그림에서 같다.


def hold(x, w, a, t):
    """각가속도 a를 t초 유지했을 때의 각도와 각속도."""
    return x + w * t + 0.5 * a * t * t, w + a * t


# 그림 1: yaw 30°에서 출발해 각가속도 0을 유지한다. 각속도는 운동 1이 10°/s, 운동 2가 30°/s.
F1_YAW, F1_W = 30.0, (10.0, 30.0)


def f1_y(yaw):
    return 240.0 - 3.0 * yaw


# 그림 2: 조각마다 N(1, 1)에서 action을 따로 뽑는다. 씨앗은 0부터 시험해 두 조건을 처음 만족하는 수를 쓴다.
F2_M = (4, 32)
F2_PANELS = ((60.0, 310.0), (370.0, 620.0))
F2_AXIS = 200.0         # 가로축. 값 0의 높이
F2_SEED_LIMIT = 10000   # 씨앗을 시험하는 상한


def f2_y(v):
    return 200.0 - 100.0 * np.asarray(v, float)


def f2_draws(seed):
    """왼쪽 칸의 운동 셋, 이어서 오른쪽 칸의 운동 셋을 뽑는다. 칸마다 (m, 조각 끝마다의 값 셋)."""
    rng = np.random.default_rng(seed)
    return [(m, [np.concatenate([[0.0], np.cumsum(rng.normal(1.0, 1.0, m)) / m]) for _ in range(3)])
            for m in F2_M]


def f2_spread(m, motions):
    """운동 셋이 평균선(시각 t에 값 t)에서 가장 멀리 벗어난 폭. 꺾은선과 직선의 차는 조각 끝에서 가장 크다."""
    t = np.arange(m + 1) / m
    return max(float(np.max(np.abs(v - t))) for v in motions)


def f2_conditions(draws):
    """지침 5절의 두 조건. (여섯 운동의 값이 모두 0과 2 사이인지, 오른쪽 칸의 폭이 왼쪽 칸의 절반 이하인지)"""
    values = np.concatenate([v for _, motions in draws for v in motions])
    (ml, left), (mr, right) = draws
    return (bool(values.min() >= 0.0 and values.max() <= 2.0),
            f2_spread(mr, right) <= 0.5 * f2_spread(ml, left))


@functools.lru_cache(maxsize=None)
def f2_seed():
    """두 조건을 처음으로 만족하는 씨앗. 상한까지 없으면 None."""
    for seed in range(F2_SEED_LIMIT):
        if all(f2_conditions(f2_draws(seed))):
            return seed
    return None


# 그림 3: 네 간격의 각가속도와 시각 0의 yaw, 각속도
F3_X = (120.0, 250.0, 380.0, 510.0, 640.0)
F3_A = (1.0, -1.0, 1.5, -0.5)
F3_YAW, F3_W = 0.0, 0.2
F3_AT = (0.0, 0.7, 1.4, 2.35, 3.8)  # 지침의 결정 시각마다의 yaw


def f3_action_y(a):
    return 60.0 - 15.0 * a


def f3_state_y(yaw):
    return 210.0 - 28.0 * np.asarray(yaw, float)


def f3_states():
    """결정 시각마다의 (yaw, 각속도)."""
    out = [(F3_YAW, F3_W)]
    for a in F3_A:
        out.append(hold(*out[-1], a, DELTA))
    return out


# 그림 4: 왼쪽 칸의 운동, 오른쪽 칸의 yaw 칸과 두 state
F4_PATH = "M60 170 C 120 160, 160 120, 220 110 C 260 104, 300 90, 340 70"
F4_X = (80.0, 150.0, 220.0, 290.0)
F4_EDGES = (20.0, 40.0, 60.0, 80.0)        # 칸의 경계(yaw)
F4_STATES = ((24.0, 10.0), (32.0, 30.0))   # (yaw, 각속도). 각가속도 0


def f4_y(yaw):
    return 200.0 - 2.5 * (yaw - 20.0)


def f4_cell(yaw):
    """yaw가 든 칸 [lo, hi)."""
    for lo, hi in zip(F4_EDGES, F4_EDGES[1:]):
        if lo <= yaw < hi:
            return (lo, hi)
    raise ValueError(yaw)


# 그림 6: yaw는 각속도 10°/s, 각가속도 20°/s². pitch는 20°에서 10°/s, 40°/s²로 오르고 한계는 40°.
F6_YAW = (10.0, 20.0)
F6_PITCH = (20.0, 10.0, 40.0)
F6_LIMIT = 40.0


def f6_limit_time():
    """pitch가 한계에 닿는 시각. ½·a·t² + w·t + (p0 − 한계) = 0의 양수 근."""
    p0, w, a = F6_PITCH
    return (-w + math.sqrt(w * w + 2.0 * a * (F6_LIMIT - p0))) / a


def f6_pitch(t):
    t = np.asarray(t, float)
    p0, w, a = F6_PITCH
    return np.where(t < f6_limit_time(), hold(p0, w, a, t)[0], F6_LIMIT)


# 그림 7: 카메라는 yaw 0°에서 20°/s로 돌고 화면의 폭은 60°. 초파리의 방향은 10 + 50t.
F7_CAM, F7_HALF, F7_FLY = (0.0, 20.0), 30.0, (10.0, 50.0)


def f7_x(t):
    return 150.0 + 380.0 * t


def f7_y(angle):
    return 130.0 - 1.6 * angle


def f7_exit_time():
    """초파리가 띠의 위 가장자리와 만나는 시각."""
    (c0, cw), (f0, fw) = F7_CAM, F7_FLY
    return (c0 + F7_HALF - f0) / (fw - cw)


# 그림 9: (action의 세로, 뽑힐 확률, 선 굵기, 다음 state의 끝 세로 넷)
F9_GATE = (110.0, 170.0)
F9_ACTIONS = ((80.0, 0.25, 1.0, (60.0, 92.0, 118.0, 132.0)),
              (140.0, 0.5, 2.0, (125.0, 145.0, 160.0, 205.0)),
              (200.0, 0.25, 1.0, (165.0, 185.0, 200.0, 215.0)))
F9_SHARES = (0.5, 0.75, 0.25)  # 지침 표의 '문 안의 몫'


def f9_share(ends):
    lo, hi = F9_GATE
    return sum(lo <= y <= hi for y in ends) / len(ends)


def f9_total():
    return sum(p * f9_share(ends) for _, p, _, ends in F9_ACTIONS)


# 그림 10: 간격마다의 reward와 discount
F10_R = (0.6, 0.8, 0.5, 0.7, 0.4, 0.0, 0.0)
F10_GAMMA = 0.8
F10_SHARES = (0.6, 0.64, 0.32, 0.3584, 0.16384)  # 지침의 몫


def f10_share(k):
    return F10_R[k] * F10_GAMMA ** k


# 그림 12: 한 번 되풀이할 때마다 차이가 0.7배가 된다.
F12_GAMMA, F12_STEPS = 0.7, 7


def f12_gaps():
    gaps = [1.0]
    for _ in range(F12_STEPS):
        gaps.append(gaps[-1] * F12_GAMMA)
    return gaps


# 그림 13: 왼쪽 칸의 유향그래프. 노드는 (가로, 세로, 반지름)
F13_NODES = {"s": (90.0, 140.0, 14.0), "a1": (190.0, 90.0, 5.0), "a2": (190.0, 190.0, 5.0),
             "n1": (300.0, 60.0, 14.0), "n2": (300.0, 140.0, 14.0), "n3": (300.0, 220.0, 14.0)}
F13_EDGES = (("s", "a1", 0.5, -1), ("s", "a2", 0.5, 1), ("a1", "n1", 0.7, -1),
             ("a1", "n2", 0.3, -1), ("a2", "n2", 0.4, 1), ("a2", "n3", 0.6, 1))  # 끝의 ±1은 숫자를 놓는 쪽


# ---------- 검산: 지침 4절 ----------

def end_variance(m, seed, n=20000):
    """끝값 (1/m)·ΣA_j를 n번 흉내 내 잰 variance. 그림의 뽑기와 따로, 같은 씨앗으로 새 생성기를 쓴다."""
    rng = np.random.default_rng(seed)
    ends = rng.normal(1.0, 1.0, (n, m)).mean(axis=1)
    return float(ends.var(ddof=1))


def checks():
    """(그림, 무엇, 계산한 값, 맞는지)의 목록."""
    rows = []

    def close(fig, what, got, want, tol):
        rows.append((fig, what, got, abs(got - want) <= tol))

    def same(fig, what, got, want):
        rows.append((fig, what, got, got == want))

    a1, a2 = (F1_YAW + w * DELTA for w in F1_W)
    close("그림 1", "1초 뒤 두 방향의 차이(도)", a2 - a1, 20.0, 1e-9)
    seed = f2_seed()
    if seed is None:
        rows.append(("그림 2", f"씨앗 0부터 {F2_SEED_LIMIT - 1}까지에서 두 조건을 만족하는 씨앗", None, False))
    else:
        draws = f2_draws(seed)
        values = np.concatenate([v for _, motions in draws for v in motions])
        in_range, narrower = f2_conditions(draws)
        (ml, left), (mr, right) = draws
        rows.append(("그림 2", f"씨앗 {seed}: 여섯 운동의 값(최소, 최대)이 0과 2 사이",
                     [round(float(values.min()), 4), round(float(values.max()), 4)], in_range))
        rows.append(("그림 2", f"씨앗 {seed}: 벗어난 폭(왼쪽, 오른쪽), 오른쪽이 왼쪽의 절반 이하",
                     [round(f2_spread(ml, left), 4), round(f2_spread(mr, right), 4)], narrower))
        for m in F2_M:
            var = end_variance(m, seed)
            close("그림 2", f"m={m} 끝값의 variance(1/m={1 / m:g})", var, 1.0 / m, 0.05 / m)
    yaw4, w4 = f3_states()[-1]
    close("그림 3", "시각 4Δ의 yaw", yaw4, 3.8, 1e-9)
    close("그림 3", "시각 4Δ의 각속도", w4, 1.2, 1e-9)
    starts = tuple(f4_cell(y) for y, _ in F4_STATES)
    ends = tuple(f4_cell(hold(y, w, 0.0, DELTA)[0]) for y, w in F4_STATES)
    same("그림 4", "두 state의 처음 칸", starts, ((20.0, 40.0), (20.0, 40.0)))
    same("그림 4", "두 state의 끝 칸", ends, ((20.0, 40.0), (60.0, 80.0)))
    close("그림 6", "pitch가 한계에 닿는 시각(초)", f6_limit_time(), 0.781, 0.0005)
    close("그림 7", "초파리가 화면을 나가는 시각(초)", f7_exit_time(), 2.0 / 3.0, 1e-12)
    close("그림 9", "P^π(s,F)", f9_total(), 0.5625, 1e-12)
    close("그림 10", "할인해 모은 합", sum(f10_share(k) for k in range(len(F10_R))), 2.08224, 1e-9)
    close("그림 12", "7번 되풀이한 뒤의 차이", f12_gaps()[-1], 0.0823543, 1e-12)
    for node in ("s", "a1", "a2"):
        close("그림 13", f"{node}에서 나가는 수의 합", sum(p for a, _, p, _ in F13_EDGES if a == node), 1.0, 1e-12)
    return rows


def consistency():
    """지침 5절이 적은 좌표가 4절과 5절의 값에서 나오는지. 어긋나면 그림이 값과 다르게 그려진다."""
    rows = []

    def near(fig, what, got, want, tol=0.05):
        g, w = np.ravel(got), np.ravel(want)
        ok = len(g) == len(w) and all(abs(a - b) <= tol for a, b in zip(g, w))
        rows.append((fig, what, np.round(np.ravel(got), 4).tolist(), ok))

    near("그림 1", "출발과 두 끝의 세로", [f1_y(F1_YAW)] + [f1_y(F1_YAW + w * DELTA) for w in F1_W], [150, 120, 60])
    near("그림 3", "결정 시각마다의 yaw", [s[0] for s in f3_states()], F3_AT, 1e-9)
    near("그림 4", "두 state의 출발과 끝의 세로",
         [f4_y(y) for y, _ in F4_STATES] + [f4_y(hold(y, w, 0.0, DELTA)[0]) for y, w in F4_STATES],
         [190, 170, 165, 95])
    t6 = f6_limit_time()
    near("그림 6", "pitch가 한계에 닿는 점", [390.0 + 230.0 * t6, 170.0 - 5.0 * (F6_LIMIT - 20.0)], [569.6, 70])
    t7 = f7_exit_time()
    near("그림 7", "띠의 네 꼭짓점",
         [(f7_x(t), f7_y(F7_CAM[0] + F7_CAM[1] * t + side * F7_HALF)) for t, side in ((0, -1), (1, -1), (1, 1), (0, 1))],
         [(150, 178), (530, 146), (530, 50), (150, 82)])
    near("그림 7", "초파리의 출발점과 나가는 점",
         [(f7_x(0.0), f7_y(F7_FLY[0])), (f7_x(t7), f7_y(F7_FLY[0] + F7_FLY[1] * t7))], [(150, 114), (403.3, 60.7)])
    near("그림 9", "action마다 문 안의 몫", [f9_share(e) for *_, e in F9_ACTIONS], F9_SHARES, 1e-12)
    near("그림 10", "return에 들어가는 몫", [f10_share(k) for k in range(5)], F10_SHARES, 1e-12)
    return rows


def verify() -> None:
    rows = checks() + consistency()
    for fig, what, got, ok in rows:
        print(f"{'통과' if ok else '실패'}  {fig:<6} {what}: {got}")
    bad = [r for r in rows if not r[3]]
    if bad:
        sys.exit(f"검산 실패 {len(bad)}건. 그림을 저장하지 않고 멈춘다.")


# ---------- 공용: 그리기 ----------

def line(ax, xs, ys, style, z=3):
    ax.plot(xs, ys, zorder=z, solid_capstyle="butt", **style)


def label(ax, x, y, text, ha="center", plus=0, va="center", color=INK, z=6):
    ax.text(x, y, text, ha=ha, va=va, fontsize=FS + plus, color=color, zorder=z)


def leader(ax, a, b):
    """라벨을 바깥으로 빼는 지시선."""
    ax.plot([a[0], b[0]], [a[1], b[1]], color=GRAY, lw=0.7, zorder=4)


def spaces(ax, xs, y0, y1):
    for x in xs:
        line(ax, [x, x], [y0, y1], AXIS, z=1)


def y_on(d, x):
    """SVG path(M과 C)의 곡선이 가로 x를 지날 때의 세로. 조각마다 가로가 한쪽으로만 간다고 본다."""
    v = bezier(d).vertices
    for i in range(0, len(v) - 1, 3):
        p = v[i:i + 4]
        if min(p[0][0], p[3][0]) <= x <= max(p[0][0], p[3][0]):
            def at(t):
                return ((1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1]
                        + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3])
            lo, hi = 0.0, 1.0
            for _ in range(60):
                mid = (lo + hi) / 2
                if (at(lo)[0] - x) * (at(mid)[0] - x) <= 0:
                    hi = mid
                else:
                    lo = mid
            return float(at((lo + hi) / 2)[1])
    raise ValueError(x)


# ---------- 그림 1 ~ 4: state와 결정 시각 ----------

def fig01():
    y0 = f1_y(F1_YAW)
    y1, y2 = (f1_y(F1_YAW + w * DELTA) for w in F1_W)
    fig = timeline(
        245,
        vlines=[(180, 40, 200, r"$n\Delta$", 220, False), (500, 40, 200, r"$(n+1)\Delta$", 220, False)],
        dots=[(180, y0, "point"), (500, y1, "lo"), (500, y2, "hi")],
        texts=[(514, y1, "운동 1", "left", 0), (514, y2, "운동 2", "left", 0),
               (194, 170, "같은 방향, 같은 action", "left", 0), (180, 26, "yaw", "center", 0)],
    )
    ax = fig.axes[0]
    line(ax, [180, 500], [y0, y1], GRAY2)
    line(ax, [180, 500], [y0, y2], HI)
    return fig


def fig02():
    fig = timeline(
        270,
        titles=[(185, 22, "조각 4개"), (495, 22, "조각 32개")],
        legend=[(200, 252, [PLAIN], "운동 셋"), (390, 252, [HI], "평균")],
    )
    ax = fig.axes[0]
    for (x0, x1), (m, motions) in zip(F2_PANELS, f2_draws(f2_seed())):
        xs = x0 + (x1 - x0) * np.arange(m + 1) / m
        for v in motions:
            line(ax, xs, f2_y(v), PLAIN)
        line(ax, [x0, x1], f2_y([0.0, 1.0]), HI, z=4)
        line(ax, [x0, x1], [F2_AXIS, F2_AXIS], AXIS, z=2)
        label(ax, x0, F2_AXIS + 16, "$0$")
        label(ax, x1, F2_AXIS + 16, r"$\Delta$")
    return fig


def fig03():
    names = ["$0$", r"$\Delta$", r"$2\Delta$", r"$3\Delta$", r"$4\Delta$"]
    fig = timeline(
        250,
        vlines=[(x, 30, 220, n, 236, False) for x, n in zip(F3_X, names)],
        texts=[(104, 60, "action", "right", 0), (104, 170, "state", "right", 0)],
    )
    ax = fig.axes[0]
    line(ax, [F3_X[0], F3_X[-1]], [60, 60], THIN, z=1)
    xs, ys = [], []
    for k, a in enumerate(F3_A):
        xs += [F3_X[k], F3_X[k + 1]]
        ys += [f3_action_y(a)] * 2
    line(ax, xs, ys, STEP)
    px, py = [], []
    for k, ((yaw, w), a) in enumerate(zip(f3_states(), F3_A)):
        t = np.linspace(0.0, DELTA, 60)
        px.append(F3_X[k] + (F3_X[k + 1] - F3_X[k]) * t / DELTA)
        py.append(f3_state_y(hold(yaw, w, a, t)[0]))
    line(ax, np.concatenate(px), np.concatenate(py), GRAY2)
    return fig


def fig04():
    (ya, wa), (yb, wb) = F4_STATES
    ea, eb = hold(ya, wa, 0.0, DELTA)[0], hold(yb, wb, 0.0, DELTA)[0]
    names = ["$0$", r"$\Delta$", r"$2\Delta$", r"$3\Delta$"]
    fig = timeline(
        260,
        vlines=[(x, 40, 212, n, 230, False) for x, n in zip(F4_X, names)]
        + [(420, 40, 212, r"$n\Delta$", 230, False), (600, 40, 212, r"$(n+1)\Delta$", 230, False)],
        curves=[(F4_PATH, HI)],
        dots=[(x, y_on(F4_PATH, x), "hi") for x in F4_X]
        + [(420, f4_y(ya), "point"), (420, f4_y(yb), "point"), (600, f4_y(ea), "lo"), (600, f4_y(eb), "hi")],
        texts=[(412, f4_y(40), r"$40\degree$", "right", 0), (412, f4_y(60), r"$60\degree$", "right", 0),
               (420, 26, "yaw", "center", 0)],
    )
    ax = fig.axes[0]
    lo, hi = f4_cell(ya)
    ax.add_patch(Rectangle((420, f4_y(hi)), 180, f4_y(lo) - f4_y(hi), facecolor=BLUE, alpha=SOFT,
                           edgecolor="none", zorder=0))
    for e in F4_EDGES:
        line(ax, [420, 600], [f4_y(e), f4_y(e)], dict(color=GRAY, lw=0.8), z=1)
    line(ax, [420, 600], [f4_y(ya), f4_y(ea)], GRAY2)
    line(ax, [420, 600], [f4_y(yb), f4_y(eb)], HI)
    return fig


# ---------- 그림 5 ~ 9: policy와 전이 ----------

def fig05():
    gate = (82, 138)
    fig = timeline(
        240,
        gates=[(510, *gate)],
        dots=[(170, 150, "point")],
        texts=[(158, 150, "$s$", "right", 3), (524, 110, "$H$", "left", 3),
               (170, 32, r"$\mathcal{S}$", "center", 4), (510, 32, r"$\mathcal{A}$", "center", 4)],
    )
    ax = fig.axes[0]
    spaces(ax, (170, 510), 48, 215)
    for y in (62, 92, 110, 128, 168, 196):
        inside = gate[0] <= y <= gate[1]
        p = arrow(ax, (170, 150), (510, y), color=BLUE if inside else GRAY, lw=1.5 if inside else 1.0)
        if not inside:
            p.set_alpha(0.7)
    return fig


def fig06():
    fig = timeline(240, titles=[(185, 30, "yaw"), (505, 30, "pitch")])
    ax = fig.axes[0]
    t = np.linspace(0.0, DELTA, 200)
    line(ax, 70 + 230 * t, 170 - 4 * hold(0.0, *F6_YAW, t)[0], HI)
    ts = f6_limit_time()
    tp = np.concatenate([np.linspace(0.0, ts, 160), [DELTA]])
    line(ax, 390 + 230 * tp, 170 - 5 * (f6_pitch(tp) - 20), HI)
    line(ax, [390, 620], [70, 70], THIN, z=1)
    label(ax, 620, 52, "pitch의 한계", ha="right")
    ax.plot([390 + 230 * ts], [70], "o", color=POINT, markersize=7.0, zorder=5)
    for x0, x1 in ((70, 300), (390, 620)):
        line(ax, [x0, x1], [190, 190], AXIS, z=2)
        label(ax, x0, 206, r"$n\Delta$")
        label(ax, x1, 206, r"$(n+1)\Delta$")
    return fig


def fig07():
    t7 = f7_exit_time()
    out = (f7_x(t7), f7_y(F7_FLY[0] + F7_FLY[1] * t7))
    end = (f7_x(1.0), f7_y(F7_FLY[0] + F7_FLY[1]))
    start = (f7_x(0.0), f7_y(F7_FLY[0]))
    fig = timeline(
        250,
        vlines=[(150, 20, 200, r"$n\Delta$", 218, False), (530, 20, 200, r"$(n+1)\Delta$", 218, False)],
        dots=[(*out, "point")],
    )
    ax = fig.axes[0]
    band = [(f7_x(t), f7_y(F7_CAM[0] + F7_CAM[1] * t + side * F7_HALF)) for t, side in ((0, -1), (1, -1), (1, 1), (0, 1))]
    ax.add_patch(Polygon(band, closed=True, facecolor=BLUE, alpha=SOFT, edgecolor="none", zorder=0))
    label(ax, 330, 124, "화면")
    line(ax, [start[0], out[0]], [start[1], out[1]], HI)
    line(ax, [out[0], end[0]], [out[1], end[1]], DASH)
    leader(ax, (out[0] + 3, out[1] + 4), (432, 98))
    label(ax, 436, 104, r"$s_{\mathrm{end}}$", ha="left", plus=3)
    leader(ax, (start[0] - 3, start[1] + 4), (124, 138))
    label(ax, 120, 146, "초파리", ha="right")
    return fig


def fig08():
    gate = (86, 136)
    fan = (95, 112, 128, 74, 168, 198)
    inside = [gate[0] <= y <= gate[1] for y in fan]
    fig = timeline(
        256,
        vlines=[(170, 62, 220, r"$n\Delta$", 238, False), (500, 62, 220, r"$(n+1)\Delta$", 238, False)],
        gates=[(500, *gate)],
        curves=[(f"M170 150 C 260 150, 380 {y}, 500 {y}", HI if on else LO) for y, on in zip(fan, inside)],
        dots=[(170, 150, "point")] + [(500, y, "hi" if on else "lo") for y, on in zip(fan, inside)],
        texts=[(158, 150, "$s$", "right", 3), (516, 111, "$F$", "left", 3),
               (335, 40, "action $a$ 유지", "center", 0)],
    )
    ax = fig.axes[0]
    ax.add_patch(Rectangle((170, 28), 330, 24, facecolor=BLUE, alpha=SOFT, edgecolor="none", zorder=0))
    return fig


def fig09(names=(r"$\pi(da\mid s)$", r"$\mathcal{P}^a(s,ds')$")):
    fig = timeline(
        266,
        gates=[(560, *F9_GATE)],
        dots=[(120, 140, "point")],
        texts=[(108, 140, "$s$", "right", 3), (120, 30, "지금의 state", "center", 0),
               (340, 30, "action", "center", 0), (560, 30, "다음 state", "center", 0),
               (230, 246, names[0], "center", 2), (450, 246, names[1], "center", 2)],
    )
    ax = fig.axes[0]
    spaces(ax, (120, 340, 560), 45, 225)
    lo, hi = F9_GATE
    for i, (y, _, width, ends) in enumerate(F9_ACTIONS):
        line(ax, [120, 340], [140, y], dict(color=GRAY, lw=width), z=2)
        for e in ends:
            line(ax, [340, 560], [y, e], IN_LINE if lo <= e <= hi else OUT_LINE, z=3 if lo <= e <= hi else 2)
        ax.plot([340], [y], "o", color=INK, markersize=6.0, zorder=5)
        label(ax, 335, y - 19, f"$a_{i + 1}$", ha="right", plus=3)
    return fig


# ---------- 그림 10 ~ 13: return, Bellman 식, 수렴, 교재와의 대응 ----------

def fig10():
    fig = timeline(270)
    ax = fig.axes[0]
    line(ax, [70, 630], [200, 200], AXIS, z=2)
    for k, r in enumerate(F10_R):
        cx = 110 + 80 * k
        share = f10_share(k)
        if r > 0:
            ax.add_patch(Rectangle((cx - 18, 200 - 100 * r), 36, 100 * r, facecolor=GRAY, alpha=0.35,
                                   edgecolor="none", zorder=1))
        if share > 0:
            ax.add_patch(Rectangle((cx - 9, 200 - 100 * share), 18, 100 * share, facecolor=BLUE,
                                   edgecolor="none", zorder=2))
        label(ax, cx, 216, f"$R_{k + 1}$", plus=2)
    line(ax, [470, 470], [44, 200], THIN, z=1)
    label(ax, 470, 32, r"$s_{\mathrm{end}}$", plus=3)
    for x, kw, text in ((170, dict(facecolor=GRAY, alpha=0.35), "받은 reward"),
                        (370, dict(facecolor=BLUE), "return에 들어가는 몫")):
        ax.add_patch(Rectangle((x, 246), 30, 12, edgecolor="none", **kw))
        label(ax, x + 38, 252, text, ha="left")
    return fig


def fig11(names=(r"$\pi(da\mid s)$", r"$\mathcal{P}^a(s,ds')$", r"$v_\pi(s')$")):
    fig = timeline(230)
    ax = fig.axes[0]
    top = (340.0, 44.0)
    mids = ((200.0, 120.0), (340.0, 120.0), (480.0, 120.0))
    bottoms = (150, 200, 250, 290, 340, 390, 430, 480, 530)
    for (x, y), w in zip(mids, (1.0, 2.5, 1.5)):
        line(ax, [top[0], x], [top[1], y], dict(color=GRAY, lw=w), z=2)
    for i, (x, y) in enumerate(mids):
        for bx in bottoms[3 * i:3 * i + 3]:
            line(ax, [x, bx], [y, 200], dict(color=BLUE, lw=1.0), z=2)
        ax.add_patch(Circle((x, y), 6, facecolor=INK, edgecolor="none", zorder=4))
    ax.add_patch(Circle(top, 12, facecolor="white", edgecolor=INK, lw=1.0, zorder=4))
    label(ax, *top, "$s$", plus=3)
    for bx in bottoms:
        ax.add_patch(Circle((bx, 200), 9, facecolor="white", edgecolor=INK, lw=1.0, zorder=4))
    for y, text in zip((90, 162, 204), names):
        label(ax, 566, y, text, ha="left", plus=2)
    return fig


def fig09_team():
    return fig09((r"$\pi(a\mid s)$", r"$\mathcal{P}^a(s,F)$"))


def fig11_team():
    return fig11((r"$\pi(a\mid s)$", r"$\mathcal{P}^a_{ss'}$", r"$v_\pi(s')$"))


def fig12():
    fig = timeline(250)
    ax = fig.axes[0]
    line(ax, [80, 80], [40, 200], AXIS, z=2)
    line(ax, [80, 620], [200, 200], AXIS, z=2)
    xs = [100 + 70 * k for k in range(F12_STEPS + 1)]
    ys = [200 - 150 * g for g in f12_gaps()]
    line(ax, xs, ys, DASH)
    ax.plot(xs, ys, "o", color=BLUE, markersize=6.5, linestyle="none", zorder=5)
    label(ax, 80, 26, "가장 큰 차이")
    label(ax, 350, 236, "되풀이한 횟수")
    label(ax, xs[0], 214, "0")
    label(ax, xs[-1], 214, str(F12_STEPS))
    return fig


def fig13():
    fig = timeline(
        280,
        titles=[(195, 16, "교재"), (515, 16, "이 문서")],
        gates=[(510, 100, 160), (630, 90, 150)],
        dots=[(400, 140, "point")],
        texts=[(388, 140, "$s$", "right", 3), (400, 38, r"$\mathcal{S}$", "center", 4),
               (510, 38, r"$\mathcal{A}$", "center", 4), (630, 38, r"$\mathcal{S}$", "center", 4),
               (520, 88, "$H$", "left", 3), (642, 120, "$F$", "left", 3),
               (455, 252, r"$\pi(H\mid s)$", "center", 2), (570, 252, r"$\mathcal{P}^a(s,F)$", "center", 2)],
    )
    ax = fig.axes[0]
    # 왼쪽 칸: 교재의 유향그래프
    for a, b, p, side in F13_EDGES:
        (x0, y0, r0), (x1, y1, r1) = F13_NODES[a], F13_NODES[b]
        d = np.array([x1 - x0, y1 - y0]) / math.hypot(x1 - x0, y1 - y0)
        arrow(ax, (x0 + (r0 + 2) * d[0], y0 + (r0 + 2) * d[1]), (x1 - (r1 + 2) * d[0], y1 - (r1 + 2) * d[1]),
              color=GRAY, lw=1.0)
        n = np.array([-d[1], d[0]]) * side
        mx, my = (x0 + x1) / 2 + 13 * n[0], (y0 + y1) / 2 + 13 * n[1]
        label(ax, mx, my, f"{p:.1f}")
    for name, (x, y, r) in F13_NODES.items():
        if r > 6:
            ax.add_patch(Circle((x, y), r, facecolor="white", edgecolor=INK, lw=1.0, zorder=4))
        else:
            ax.add_patch(Circle((x, y), r, facecolor=INK, edgecolor="none", zorder=4))
    label(ax, 90, 140, "$s$", plus=3)
    label(ax, 190, 74, "$a_1$", plus=3)
    label(ax, 190, 207, "$a_2$", plus=3)
    # 오른쪽 칸: 이 문서
    spaces(ax, (400, 510, 630), 50, 230)
    for yh, yf in ((108, 100), (130, 120), (152, 140)):
        line(ax, [400, 510], [140, yh], IN_LINE)
        line(ax, [510, 630], [yh, yf], IN_LINE)
    return fig


# ---------- 그림 14: 끊어지며 바뀌는 규칙. 본문에서는 그림 3 ----------

F14_X = (200, 340, 480)   # 화살의 가로
F14_ZERO = 115            # 각속도 0의 높이


def fig14():
    fig = timeline(
        230,
        dots=[(110, F14_ZERO, "point")],
        texts=[(110, F14_ZERO - 17, "출발", "center", 0), (78, F14_ZERO, "$0$", "right", 0),
               (90, 18, "yaw의 각속도", "center", 0), (620, 216, "시간", "center", 0)],
    )
    ax = fig.axes[0]
    line(ax, [90, 90], [30, 200], AXIS, z=2)
    line(ax, [90, 620], [200, 200], AXIS, z=2)
    line(ax, [90, 620], [F14_ZERO, F14_ZERO], THIN, z=1)
    for x in F14_X:
        arrow(ax, (x, 50), (x, 88), color=BLUE, lw=1.6)
        arrow(ax, (x, 180), (x, 142), color=BLUE, lw=1.6)
    label(ax, 560, 69, "줄이는 쪽", ha="left", color=BLUE)
    label(ax, 560, 161, "늘리는 쪽", ha="left", color=BLUE)
    return fig


FIGURES = [("03-fig01-same-direction", fig01), ("03-fig02-averaging", fig02),
           ("03-fig03-decision-times", fig03), ("03-fig04-time-vs-state-split", fig04),
           ("03-fig05-policy", fig05), ("03-fig06-yaw-pitch", fig06), ("03-fig07-exit", fig07),
           ("03-fig08-transition", fig08), ("03-fig09-policy-then-transition", fig09),
           ("03-fig10-reward-return", fig10), ("03-fig11-bellman", fig11),
           ("03-fig12-contraction", fig12), ("03-fig13-graph-and-kernel", fig13),
           ("03-fig14-switching-rule", fig14),
           ("03-fig09-policy-then-transition-team", fig09_team), ("03-fig11-bellman-team", fig11_team)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", type=Path, default=None, help="확인용 PNG를 쓸 폴더")
    args = ap.parse_args()
    verify()
    base.setup()
    plt.rcParams["svg.hashsalt"] = "03-figures"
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
