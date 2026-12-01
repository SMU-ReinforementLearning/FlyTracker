#!/usr/bin/env bash
# #85. 기준선과 #51 모델 12개를 seed 20000-20199 에서 재고, sac-beam 세 모델은 행동을 분포에서 뽑아 한 번 더 잰다.
# worktree 루트에서 돌린다:  bash docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis/run_all.sh [모델 폴더] [동시에 돌릴 수]
set -u
MODELS="${1:-../FlyTracker-51/runs/g51}"
JOBS="${2:-8}"
HERE="docs/issues/chore/85-chore-sac-alone-near-miss-diagnosis"
OUT="runs/d85"
mkdir -p "$OUT/logs"
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8

one() {  # one <spec> <이름> [--stochastic]
  uv run --no-sync python "$HERE/measure_tracking.py" "$1" --name "$2" --out "$OUT" ${3:-} > "$OUT/logs/$2.log" 2>&1
  echo "done $2 ($?)"
}

running=0
launch() {
  one "$@" &
  running=$((running + 1))
  if [ "$running" -ge "$JOBS" ]; then
    wait -n
    running=$((running - 1))
  fi
}

launch baseline baseline
for cond in sac-beam sac-angle sac-beam-assist sac-angle-assist; do
  for s in 0 1 2; do
    launch "$MODELS/$cond-s$s/2026-11-15_151701_$cond-s$s" "$cond-s$s"
  done
done
for s in 0 1 2; do
  launch "$MODELS/sac-beam-s$s/2026-11-15_151701_sac-beam-s$s" "sac-beam-s$s-stochastic" --stochastic
done
wait
echo "all done"
