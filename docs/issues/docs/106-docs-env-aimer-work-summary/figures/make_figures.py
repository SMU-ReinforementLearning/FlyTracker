"""Figures for env-aimer-summary.md. Run: uv run --no-project --with matplotlib python make_figures.py"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = Path(__file__).resolve().parent
STYLE = HERE.parents[4] / ".claude/skills/report-figures/assets/grayscale.mplstyle"
if STYLE.exists():
    plt.style.use(str(STYLE))
plt.rcParams["font.family"] = ["Malgun Gothic"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.hashsalt"] = "flytracker-106"

INK = "#333333"
RULE_FILL = "#e6e6e6"
MODEL_FILL = "#dbe9f4"
ACCENT = "#0072B2"
GRAY = "#8c8c8c"
LINE = "#d9d9d9"


def box(ax, x0, cy, w, h, text, kind, size=8):  # figcheck: diagram
    kinds = {
        "rule": dict(facecolor=RULE_FILL, edgecolor=INK),
        "model": dict(facecolor=MODEL_FILL, edgecolor=ACCENT),
        "none": dict(facecolor="white", edgecolor=GRAY, linestyle=(0, (3, 3))),
        "plain": dict(facecolor="white", edgecolor=INK),
    }
    style = dict(linewidth=1.0, linestyle="-")
    style.update(kinds[kind])
    ax.add_patch(Rectangle((x0, cy - h / 2), w, h, **style))
    ax.text(x0 + w / 2, cy, text, ha="center", va="center", fontsize=size, color=INK)


def arrow(ax, p, q, scale=9):  # figcheck: diagram
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=scale,
                                 linewidth=1.0, color=INK, shrinkA=0, shrinkB=0))


def rail(ax, pts):  # figcheck: diagram
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=INK, linewidth=1.0,
            solid_capstyle="butt", solid_joinstyle="miter")


def sac_parts():  # figcheck: diagram
    """What SAC holds and what each part hands to the next."""
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    ax.set_xlim(0, 104)
    ax.set_ylim(0, 56)
    ax.axis("off")
    W, H = 20, 8
    top, low = 47, 19
    xe, xa, xt = 2, 37, 79        # left edges: 환경 / actor and critic / target network
    PAD, HI, GAP = 1.5, 6.5, 1.5   # a pair of networks sits in one outline
    GH = 2 * HI + GAP + 2 * PAD
    WT = W + 2.5

    def pair(x0, w, name):
        ax.add_patch(Rectangle((x0 - PAD, low - GH / 2), w + 2 * PAD, GH, facecolor="white", edgecolor=GRAY, linewidth=0.8))
        for k, dy in ((1, 1), (2, -1)):
            box(ax, x0, low + dy * (HI + GAP) / 2, w, HI, f"{name} {k}", "model", size=9)

    def label(x, y, text, ha="center", va="center"):
        ax.text(x, y, text, ha=ha, va=va, fontsize=8, color=INK)

    box(ax, xe, top, W, H, "환경", "plain", size=9)
    box(ax, xa, top, W, H, "actor", "model", size=9)
    box(ax, xe, low, W, H, "replay buffer", "plain", size=9)
    pair(xa, W, "critic")
    pair(xt, WT, "target network")

    mid = (xe + W + xa) / 2
    arrow(ax, (xe + W, top + 2), (xa, top + 2))
    label(mid, top + 3.9, "관측")
    arrow(ax, (xa, top - 2), (xe + W, top - 2))
    label(mid, top - 3.9, "행동")
    arrow(ax, (xe + W / 2, top - H / 2), (xe + W / 2, low + H / 2))
    label(xe + W / 2 + 1.5, (top + low) / 2, "경험", ha="left")
    arrow(ax, (xe + W, low), (xa - PAD, low))
    label((xe + W + xa - PAD) / 2, low + 1.9, "경험 256개")
    arrow(ax, (xa + W / 2, low + GH / 2), (xa + W / 2, top - H / 2))
    label(xa + W / 2 + 1.5, (low + GH / 2 + top - H / 2) / 2, "둘 중 작은 Q값", ha="left")
    mid2 = (xa + W + xt) / 2
    arrow(ax, (xt - PAD, low + 2), (xa + W + PAD, low + 2))
    label(mid2, low + 3.9, "둘 중 작은 목표값")
    arrow(ax, (xa + W + PAD, low - 2), (xt - PAD, low - 2))
    label(mid2, low - 3.9, "가중치 0.5%")

    box(ax, xe, 3, 4, 3.0, "", "model")
    label(xe + 5.5, 3, "신경망", ha="left")

    for ext in ("png", "svg"):
        fig.savefig(HERE / f"sac-parts.{ext}", metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


def action_space():
    """Turn actions an agent can pick: the five discrete ones (wrappers.DISCRETE_ACTIONS) against the continuous square."""
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 3.5), sharey=True)
    for ax, name in zip(axes, ["이산 행동", "연속 행동"]):
        ax.set_title(name, fontsize=10, color="#333333")
        ax.set_xlim(-1.3, 1.3)
        ax.set_ylim(-1.3, 1.3)
        ax.set_aspect("equal")
        ax.set_xticks([-1, 0, 1])
        ax.set_yticks([-1, 0, 1])
        ax.set_xlabel("좌우 회전")
    axes[0].set_ylabel("위아래 회전")
    xs, ys = zip((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
    axes[0].plot(xs, ys, "o", color="#8c8c8c", markersize=9, markeredgecolor="#333333", zorder=5)
    axes[1].add_patch(Rectangle((-1, -1), 2, 2, facecolor="#0072B2", edgecolor="none", alpha=0.15, zorder=3))
    axes[1].add_patch(Rectangle((-1, -1), 2, 2, facecolor="none", edgecolor="#0072B2", linewidth=1.6, zorder=4))
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(HERE / f"action-space.{ext}", metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


def aimer_history():  # figcheck: diagram
    fig, ax = plt.subplots(figsize=(7.5, 8.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(3, 100)
    ax.axis("off")

    COL = [23, 49, 75]        # left edge of the v0, v1, v2 columns
    BW, BG, BH = 7.4, 0.5, 6.5
    CW = 3 * BW + 2 * BG
    y1, y2, y3, y4, y5, y6 = 84, 74, 63.5, 49.5, 33, 19
    DY = 0.5                  # boxes sit this far below the row centre

    def bx(c, k):             # centre x of part k (0 탐색, 1 조준, 2 발사) in column c
        return COL[c] + k * (BW + BG) + BW / 2

    def top(y):               # top of a card (above its title)
        return y + 7.2

    def bottom(y):            # bottom of a card's boxes
        return y - DY - BH / 2

    for c, name in enumerate(["포획기 v0", "포획기 v1", "포획기 v2"]):
        ax.text(COL[c] + CW / 2, 97.5, name, ha="center", va="center", fontsize=10, color=INK, fontweight="bold")
        for k, part in enumerate(["탐색", "조준", "발사"]):
            ax.text(bx(c, k), 93.8, part, ha="center", va="center", fontsize=7.5, color=INK)
    for y in (79, 69.3, 57, 43.2, 25.2, 12.5):
        ax.plot([0, 100], [y, y], color=LINE, linewidth=0.8, zorder=0)
    for x in (47.6, 73.6):
        ax.plot([x, x], [12.5, 99.5], color=LINE, linewidth=0.8, zorder=0)

    def env(y, name, lines):
        ax.text(1, y + 3.4, name, ha="left", va="center", fontsize=8.5, color=INK, fontweight="bold")
        ax.text(1, y + 1.4, lines, ha="left", va="top", fontsize=7.5, color=INK, linespacing=1.45)

    def card(c, y, title, parts):
        ax.text(COL[c] + CW / 2, y + 4.1, title, ha="center", va="bottom", fontsize=7, color=INK, linespacing=1.35)
        for k, kind in enumerate(parts):
            x0 = COL[c] + k * (BW + BG)
            if kind == "mixed":
                box(ax, x0, y - DY + BH / 4, BW, BH / 2, "규칙", "rule", size=7)
                box(ax, x0, y - DY - BH / 4, BW, BH / 2, "+ 보정", "model", size=7)
            else:
                box(ax, x0, y - DY, BW, BH, {"rule": "규칙", "model": "모델", "none": "없음"}[kind], kind)

    def score(c, y, text):
        ax.text(COL[c] + CW / 2, y, text, ha="center", va="center", fontsize=8, color=INK)

    def note(x, y, text, ha="center"):
        ax.text(x, y, text, ha=ha, va="center", fontsize=7.5, color=INK, linespacing=1.2,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.8))

    env(y1, "환경 버전 1 ~ 2", "산탄 가정\n3° 안, 0.2초 유지")
    env(y2, "환경 버전 3", "레이저 가정\n1.25mm 안, 0.15초 유지")
    env(y3, "환경 버전 4", "관측에 초파리 방향의\n각속도 추가")
    env(y4, "환경 버전 5", "벌점을 빔까지\n거리로 교체")
    env(y5, "환경 버전 6", "레이저 발사 도입")
    env(y6, "환경 버전 7", "빔에 닿으면\n달아나는 초파리")

    card(0, y1, "feedback 조준 · 99.5%", ["rule", "rule", "none"])
    card(2, y1, "첫 SAC 모델 · 98.0%\n각속도 행동", ["model", "model", "none"])
    score(0, y2, "2.5%")
    score(2, y2, "0.1%")
    card(0, y3, "feedforward + feedback · 100%", ["rule", "rule", "none"])
    card(1, y4, "조준 보조 모델 · 97.5%\n각속도 행동", ["model", "mixed", "none"])
    card(0, y5, "발사 규칙 추가 · 99.0%", ["rule", "rule", "rule"])
    card(1, y5, "포획기 v1 · 97.3%", ["model", "mixed", "rule"])
    card(2, y5, "각가속도 모델 · 98.2%\n각가속도 행동", ["model", "model", "rule"])
    score(0, y6, "96.0%")
    score(1, y6, "78.0%")
    score(2, y6, "포획기 v2로 결정 · 84.3%")

    # v0: search rule carried from the first rule set to the revised one
    arrow(ax, (bx(0, 0), bottom(y1)), (bx(0, 0), top(y3)))
    note(bx(0, 0) + 1.0, y2 + 3.4, "탐색 규칙", ha="left")

    # v0: search and aim rules carried to the version with the fire rule
    for k in (0, 1):
        arrow(ax, (bx(0, k), bottom(y3)), (bx(0, k), top(y5)))
    note((bx(0, 0) + bx(0, 1)) / 2, y4, "같은\n규칙")

    # aim rule: revised v0 -> aim-assist model
    ya = y3 - DY
    rail(ax, [(COL[0] + CW, ya), (bx(1, 1), ya)])
    arrow(ax, (bx(1, 1), ya), (bx(1, 1), top(y4) + 2.0))
    note((COL[0] + CW + bx(1, 1)) / 2 + 0.5, ya + 1.9, "조준 규칙")

    # aim-assist model -> v1 (same model)
    for k in (0, 1):
        arrow(ax, (bx(1, k), bottom(y4)), (bx(1, k), top(y5)))
    note((bx(1, 0) + bx(1, 1)) / 2, (bottom(y4) + top(y5)) / 2, "같은\n모델")

    # fire rule: v0 -> v1, v2 (bus under the version 6 row)
    yb = bottom(y5) - 2.3
    rail(ax, [(bx(0, 2), bottom(y5)), (bx(0, 2), yb), (bx(2, 2), yb)])
    arrow(ax, (bx(1, 2), yb), (bx(1, 2), bottom(y5)), scale=7)
    arrow(ax, (bx(2, 2), yb), (bx(2, 2), bottom(y5)), scale=7)
    note((bx(0, 2) + bx(1, 2)) / 2, yb, "발사 규칙")

    # legend
    ly = 7
    for x, (kind, name) in zip((1, 15, 35), [("rule", "규칙"), ("model", "학습한 모델"), ("none", "환경에 없는 행동")]):
        box(ax, x, ly, 4, 3.0, "", kind)
        ax.text(x + 5.5, ly, name, ha="left", va="center", fontsize=8, color=INK)
    arrow(ax, (59, ly), (64, ly), scale=8)
    ax.text(65.5, ly, "이어받음", ha="left", va="center", fontsize=8, color=INK)

    for ext in ("png", "svg"):
        fig.savefig(HERE / f"aimer-history.{ext}", metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


def aim_rule():
    """Aimer turn rate against aim error for the two aim rules (example: fly direction 10 deg/s, gain 5)."""
    fly, k = 10.0, 5.0
    xs = [0, 6]
    fig, ax = plt.subplots(figsize=(5.4, 3.7))
    ax.plot(xs, [k * x for x in xs], color="#8c8c8c", linewidth=2.0)
    ax.plot(xs, [fly + k * x for x in xs], color="#0072B2", linewidth=2.2)
    ax.axhline(fly, color="#4d4d4d", linewidth=1.0, linestyle="--")
    ax.plot([fly / k], [fly], "o", color="#8c8c8c", markersize=7, markeredgecolor="#333333", zorder=5)
    ax.plot([0], [fly], "o", color="#0072B2", markersize=7, markeredgecolor="#333333", zorder=5, clip_on=False)
    ax.plot([fly / k, fly / k], [0, fly], color="#8c8c8c", linewidth=0.8, linestyle=":")
    ax.text(5.9, k * 5.9 - 3.5, "feedback", ha="right", va="top", fontsize=9, color="#4d4d4d")
    ax.text(4.9, fly + k * 4.9 + 1.5, "feedforward + feedback", ha="right", va="bottom", fontsize=9, color="#0072B2")
    ax.text(5.95, fly + 1.0, "초파리 방향의 각속도", ha="right", va="bottom", fontsize=8, color="#333333")
    ax.text(fly / k + 0.12, fly - 1.2, "2°", ha="left", va="top", fontsize=9, color="#333333")
    ax.text(0.12, fly + 1.2, "0°", ha="left", va="bottom", fontsize=9, color="#0072B2")
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 45)
    ax.set_xlabel("조준 오차 (°)")
    ax.set_ylabel("포획기의 각속도 (°/s)")
    ax.set_yticks([0, 10, 20, 30, 40])
    for ext in ("png", "svg"):
        fig.savefig(HERE / f"aim-rule.{ext}", metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    sac_parts()
    action_space()
    aimer_history()
    aim_rule()
