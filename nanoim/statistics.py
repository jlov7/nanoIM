"""Deterministic statistical-rigor utilities for nanoIM evidence.

Pure-stdlib implementations of:

- Percentile bootstrap confidence intervals over a mean.
- Two-sided paired permutation tests over a per-example correctness difference.

Both are seeded so results are bit-reproducible across machines and runs.
"""

from __future__ import annotations

import random
from collections.abc import Sequence


def bootstrap_ci(
    values: Sequence[float],
    *,
    alpha: float = 0.05,
    n_resamples: int = 10_000,
    seed: int = 7,
) -> dict[str, float]:
    """Percentile bootstrap CI for the mean of values.

    Returns a mapping with the point estimate (`mean`), the lower and upper
    bounds at the requested level, and the number of samples / resamples
    used. The seeded random.Random makes the result deterministic.
    """
    n = len(values)
    if n == 0:
        return {
            "mean": 0.0,
            "lower": 0.0,
            "upper": 0.0,
            "alpha": float(alpha),
            "n_samples": 0,
            "n_resamples": 0,
        }
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        total = 0.0
        for _ in range(n):
            total += values[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    lo_idx = int((alpha / 2.0) * n_resamples)
    hi_idx = int((1.0 - alpha / 2.0) * n_resamples) - 1
    hi_idx = max(0, min(hi_idx, n_resamples - 1))
    return {
        "mean": sum(values) / n,
        "lower": means[lo_idx],
        "upper": means[hi_idx],
        "alpha": float(alpha),
        "n_samples": n,
        "n_resamples": n_resamples,
    }


def paired_permutation_test(
    a: Sequence[float],
    b: Sequence[float],
    *,
    n_resamples: int = 10_000,
    seed: int = 7,
) -> dict[str, float]:
    """Two-sided paired permutation test for mean(a) - mean(b) != 0.

    For each resample, each paired difference is randomly flipped in sign
    with probability 0.5; the empirical p-value is the fraction of
    resamples whose absolute mean difference is at least the observed one.
    Returns observed_diff, p_value, n_samples, n_resamples.
    """
    if len(a) != len(b):
        raise ValueError(
            f"paired samples must have the same length: {len(a)} vs {len(b)}"
        )
    n = len(a)
    if n == 0:
        return {
            "observed_diff": 0.0,
            "p_value": 1.0,
            "n_samples": 0,
            "n_resamples": 0,
        }
    diffs = [float(ai) - float(bi) for ai, bi in zip(a, b, strict=True)]
    observed = sum(diffs) / n
    abs_observed = abs(observed)
    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_resamples):
        total = 0.0
        for d in diffs:
            total += d if rng.random() < 0.5 else -d
        if abs(total / n) >= abs_observed - 1e-15:
            extreme += 1
    return {
        "observed_diff": observed,
        "p_value": extreme / n_resamples,
        "n_samples": n,
        "n_resamples": n_resamples,
    }
