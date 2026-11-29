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

def box(ax, x0, cy, w, h, text, kind, size=8.5, dashed=False):  # figcheck: diagram
    kinds = {
        "rule": dict(facecolor=RULE_FILL, edgecolor=INK),
        "model": dict(facecolor=MODEL_FILL, edgecolor=ACCENT),
        "none": dict(facecolor="white", edgecolor=GRAY, linestyle=(0, (3, 3))),
    }
    style = dict(linewidth=1.0, linestyle="-")
    style.update(kinds[kind])
    if dashed:
        style["linestyle"] = (0, (4, 3))
    ax.add_patch(Rectangle((x0, cy - h / 2), w, h, **style))
    ax.text(x0 + w / 2, cy, text, ha="center", va="center", fontsize=size, color=INK)


def arrow(ax, p, q, scale=9):  # figcheck: diagram
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=scale,
                                 linewidth=1.0, color=INK, shrinkA=0, shrinkB=0))


def rail(ax, pts):  # figcheck: diagram
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=INK, linewidth=1.0,
            solid_capstyle="butt", solid_joinstyle="miter")


def aimer_history():  # figcheck: diagram
    fig, ax = plt.subplots(figsize=(7.5, 7.4))
    ax.set_xlim(0, 103)
    ax.set_ylim(-1, 101)
    ax.axis("off")

    # main group: three part columns
    X = [22, 39.5, 57]
    W, H = 11.5, 7
    yA, yB, yC, yD, yE, yF = 88, 74, 60, 46, 32, 18

    for x, name in zip(X, ["탐색", "조준", "발사"]):
        ax.text(x + W / 2, 97.5, name, ha="center", va="center", fontsize=9, color=INK, fontweight="bold")
    ax.text(74, 97.5, "환경", ha="left", va="center", fontsize=9, color=INK, fontweight="bold")
    for y in (81, 67, 53, 25, 10):
        ax.plot([0, 103], [y, y], color=LINE, linewidth=0.8, zorder=0)

    def label(y, title, sub, bold=True):
        ax.text(1, y + 1.7, title, ha="left", va="center", fontsize=9, color=INK,
                fontweight="bold" if bold else "normal")
        if sub:
            ax.text(1, y - 2.0, sub, ha="left", va="center", fontsize=7.5, color=INK)

    def row(y, parts):
        for x, (kind, text) in zip(X, parts):
            if kind == "mixed":
                box(ax, x, y, 4.7, H, "규칙", "rule", size=7.5)
                box(ax, x + 4.7, y, W - 4.7, H, "+ 보정", "model", size=7.5)
            else:
                box(ax, x, y, W, H, text, kind)

    R, M, N = ("rule", "규칙"), ("model", "모델"), ("none", "없음")

    label(yA, "포획기 v0", "학습 없음")
    row(yA, [R, R, R])
    label(yB, "첫 SAC 모델", "588/600")
    row(yB, [M, M, N])
    label(yC, "조준 보조 모델", "585/600")
    row(yC, [M, ("mixed", ""), N])
    label(yD, "포획기 v1", "584/600")
    row(yD, [M, ("mixed", ""), R])
    label(yE, "각가속도 모델", "589/600")
    row(yE, [M, M, R])
    label(yF, "포획기 v2", "506/600")
    row(yF, [M, M, R])

    def env(y, name, lines):
        ax.text(74, y + 3.2, name, ha="left", va="center", fontsize=8.5, color=INK, fontweight="bold")
        ax.text(74, y - 1.6, lines, ha="left", va="center", fontsize=7.5, color=INK, linespacing=1.45)

    env(yB, "환경 버전 2", "산탄 가정\n조준선 3° 안, 0.2초 유지")
    env(yC, "환경 버전 5", "레이저 가정\n조준선 1.25mm 안, 0.15초 유지")
    env((yD + yE) / 2, "환경 버전 6", "레이저 발사 도입\n발사 0.15초 동안 조준선 1.25mm 안")
    ax.plot([72, 72], [yE - H / 2, yD + H / 2], color=GRAY, linewidth=1.0)
    env(yF, "환경 버전 7", "빔에 닿으면 놀라\n달아나는 초파리")
    # inherited: v0 aim rule -> aim-assist model
    rx = X[1] - 2
    rail(ax, [(X[1], yA), (rx, yA), (rx, yC)])
    arrow(ax, (rx, yC), (X[1], yC), scale=7)
    ax.text(rx - 1.5, (yA + yC) / 2, "조준 규칙", rotation=90, ha="center", va="center", fontsize=7.5, color=INK)

    # inherited: v0 fire rule -> v1, v2
    fx = X[2] - 2
    rail(ax, [(X[2], yA), (fx, yA), (fx, yF)])
    arrow(ax, (fx, yD), (X[2], yD), scale=7)
    arrow(ax, (fx, yE), (X[2], yE), scale=7)
    arrow(ax, (fx, yF), (X[2], yF), scale=7)
    ax.text(fx - 1.5, (yA + yC) / 2, "발사 규칙", rotation=90, ha="center", va="center", fontsize=7.5, color=INK)

    # inherited: aim-assist model -> v1 (same model)
    for top, bottom in ((yC, yD), (yE, yF)):
        for x in (X[0] + W / 2, X[1] + W / 2):
            arrow(ax, (x, top - H / 2), (x, bottom + H / 2))
        ax.text((X[0] + W + X[1]) / 2, (top + bottom) / 2, "같은\n모델", ha="center", va="center",
                fontsize=7.5, color=INK, linespacing=1.2)

    # legend
    ly = 4.5
    for x, (kind, name) in zip((1, 14, 33), [("rule", "규칙"), ("model", "학습한 모델"), ("none", "환경에 없는 행동")]):
        box(ax, x, ly, 4, 3.2, "", kind)
        ax.text(x + 5.5, ly, name, ha="left", va="center", fontsize=8, color=INK)
    arrow(ax, (56, ly), (61, ly), scale=8)
    ax.text(62.5, ly, "이어받음", ha="left", va="center", fontsize=8, color=INK)

    for ext in ("png", "svg"):
        fig.savefig(HERE / f"aimer-history.{ext}", metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    aimer_history()
