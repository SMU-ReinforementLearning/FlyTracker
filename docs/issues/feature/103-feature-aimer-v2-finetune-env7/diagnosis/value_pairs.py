"""Issue #103 diagnosis: paired difference of the discounted start return between two outputs of value_check.py.

usage: python value_pairs.py <dir> <label A> <label B> [...more pairs as A B]

Same seeds in both files. Prints mean of B - A for `g0_soft`, a 95% bootstrap interval (10,000 resamples, seed 42)
and the share of resamples in which B is higher.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np


def col(path: Path, key: str) -> np.ndarray:
    return np.array([float(r[key]) for r in csv.DictReader(open(path, encoding="utf-8"))])


def main() -> None:
    d = Path(sys.argv[1])
    rng = np.random.default_rng(42)
    for a, b in zip(sys.argv[2::2], sys.argv[3::2]):
        diff = col(d / f"{b}.csv", "g0_soft") - col(d / f"{a}.csv", "g0_soft")
        means = diff[rng.integers(0, diff.size, (10000, diff.size))].mean(axis=1)
        lo, hi = np.percentile(means, [2.5, 97.5])
        print(f"{a} -> {b}: n={diff.size} mean {diff.mean():+.3f}  95% [{lo:+.3f}, {hi:+.3f}]  P(B higher) {float((means > 0).mean()):.3f}")


if __name__ == "__main__":
    main()
