"""#85. 지금의 쏘는 규칙(빔이 반경 안이면 쏜다)이 쏜 순간에 그 한 발이 맞을지를 얼마나 맞히는지 본다.

measure_tracking.py 의 기록은 발사를 끈 채 잰 것이라, 어느 순간에 쐈다면 맞았을지를 모든 순간에 대해 셀 수 있다.
행동을 정하는 순간에 빔이 반경(1.25mm) 안이면 "쏠 수 있는 순간"이다. 그 step 부터 물리 step 15개(0.15초) 내내 반경 안이면 명중이다.
머문 시간은 그 순간까지 반경 안에 이어서 있던 시간이다. 규칙은 들어온 첫 순간(머문 시간 0.02초)에 쏜다.
규칙은 관측으로 어림한 거리를 쓰지만 여기서는 참값을 썼다.

    uv run python docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis/fire_timing.py runs/d85 > data/fire-timing.md
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

NAMES = ["baseline"] + [f"{c}-s{s}" for c in ("sac-beam-assist", "sac-beam") for s in range(3)]
RADIUS_MM = 1.25
SHOT = 15  # 물리 step
DWELL = (1, 2, 3, 4, 6, 8)  # 행동 step. 마지막 칸은 그 이상


def main() -> None:
    src = Path(sys.argv[1])
    print("## Would a shot fired now hit? (radius 1.25 mm, shot 0.15 s, fire held off while recording)\n")
    print("| aimer | moments in radius | hit if fired at any of them | entries into the radius | hit if fired on entry | "
          + " | ".join(f"in radius for {k * 0.02:.2f} s" + ("+" if k == DWELL[-1] else "") for k in DWELL) + " |")
    print("|" + " --- |" * (5 + len(DWELL)))
    for name in NAMES:
        d = np.load(src / f"{name}.npz")
        inside_p = d["vis_phys"] & (d["bd_phys"] * 1000 <= RADIUS_MM)
        n, phys = inside_p.shape
        state = inside_p[:, 1::2]  # 행동 step 이 끝났을 때의 상태. state[:, s-1] 을 보고 step s 의 행동을 정한다
        steps = state.shape[1]
        hits = {k: [0, 0] for k in DWELL}
        total = [0, 0]
        for ep in range(n):
            dwell = 0
            for s in range(1, steps):
                dwell = dwell + 1 if state[ep, s - 1] else 0
                if dwell == 0 or 2 * s + SHOT > phys:
                    continue
                hit = bool(inside_p[ep, 2 * s : 2 * s + SHOT].all())
                total[0] += 1
                total[1] += hit
                key = max(k for k in DWELL if k <= dwell)
                hits[key][0] += 1
                hits[key][1] += hit
        cell = lambda c: f"{c[1] / c[0]:.2f} ({c[0]})" if c[0] else ""  # noqa: E731
        e = hits[1]
        print(f"| {name} | {total[0]} | {total[1] / max(total[0], 1):.2f} | {e[0]} | {e[1] / max(e[0], 1):.2f} | " + " | ".join(cell(hits[k]) for k in DWELL) + " |")
    print("\nCells: share of shots that would hit, with the number of moments in brackets.")


if __name__ == "__main__":
    main()
