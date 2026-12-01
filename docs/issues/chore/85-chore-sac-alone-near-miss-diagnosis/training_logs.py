"""#85. #51 학습 로그(tensorboard)에서 학습 중 에피소드 길이, 보상, entropy 계수를 꺼낸다.

에피소드는 500 step(10초)에서 끊기므로, 최근 에피소드 평균 길이가 500 보다 짧으면 그만큼 포획이 있었다는 뜻이다.

    uv run python docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis/training_logs.py [모델 폴더] > data/training-logs.md
"""

from __future__ import annotations

import sys
from pathlib import Path

from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

MODELS = Path(sys.argv[1] if len(sys.argv) > 1 else "../FlyTracker-51/runs/g51")
TAGS = ("rollout/ep_len_mean", "rollout/ep_rew_mean", "train/ent_coef")
AT = (50_000, 100_000, 200_000, 300_000, 500_000, 700_000, 1_000_000)


def main() -> None:
    print("| run | tag | " + " | ".join(f"{s // 1000}k" for s in AT) + " |")
    print("| --- | --- | " + " | ".join("---" for _ in AT) + " |")
    for cond in ("sac-beam", "sac-angle", "sac-beam-assist", "sac-angle-assist"):
        for seed in range(3):
            name = f"{cond}-s{seed}"
            tb = next((MODELS / name).glob("*/tb/*"))
            acc = EventAccumulator(str(tb), size_guidance={"scalars": 0})
            acc.Reload()
            for tag in TAGS:
                events = acc.Scalars(tag)
                cells = []
                for at in AT:
                    e = min(events, key=lambda x: abs(x.step - at))
                    cells.append(f"{e.value:.4g}")
                print(f"| {name} | {tag} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
