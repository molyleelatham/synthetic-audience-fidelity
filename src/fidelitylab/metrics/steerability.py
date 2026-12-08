"""Does a demographic move synthetic answers the way it moves real ones?

Steerability here is not a causal claim. It asks whether the ordering of
subgroup mean ranks agrees. A method that ignores the persona (the uniform
draw, or an unconditioned model) has flat subgroup means, so the correlation
is undefined rather than reported as zero.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict

FloatArray = NDArray[np.float64]


class SteerResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    correlation: float | None
    sign_agreement: float | None
    n_groups: int
    n_pairs: int
    note: str | None = None


def pearson(left: FloatArray, right: FloatArray) -> float | None:
    left_arr = np.asarray(left, dtype=np.float64)
    right_arr = np.asarray(right, dtype=np.float64)
    if left_arr.shape != right_arr.shape or left_arr.size < 2:
        return None
    if float(left_arr.std()) == 0.0 or float(right_arr.std()) == 0.0:
        return None
    coefficient = np.corrcoef(left_arr, right_arr)[0, 1]
    if not np.isfinite(coefficient):
        return None
    return float(coefficient)


def compare_subgroup_means(
    real_means: dict[str, float],
    synthetic_means: dict[str, float],
    *,
    min_groups: int = 3,
) -> SteerResult:
    groups = sorted(set(real_means) & set(synthetic_means))
    if len(groups) < min_groups:
        return SteerResult(
            correlation=None,
            sign_agreement=None,
            n_groups=len(groups),
            n_pairs=0,
            note=f"fewer than {min_groups} groups in common",
        )
    real = np.array([real_means[group] for group in groups], dtype=np.float64)
    synthetic = np.array([synthetic_means[group] for group in groups], dtype=np.float64)
    correlation = pearson(real, synthetic)
    agreements = 0
    pairs = 0
    for left, right in combinations(range(len(groups)), 2):
        real_gap = float(real[left] - real[right])
        if abs(real_gap) < 1e-12:
            continue
        pairs += 1
        synthetic_gap = float(synthetic[left] - synthetic[right])
        if real_gap * synthetic_gap > 0:
            agreements += 1
    sign_agreement = (agreements / pairs) if pairs else None
    note = None
    if correlation is None:
        note = (
            "synthetic subgroup means do not vary"
            if float(synthetic.std()) == 0
            else ("correlation undefined")
        )
    return SteerResult(
        correlation=correlation,
        sign_agreement=sign_agreement,
        n_groups=len(groups),
        n_pairs=pairs,
        note=note,
    )


def ordinal_mean(shares: FloatArray) -> float:
    array = np.asarray(shares, dtype=np.float64)
    total = float(array.sum())
    if total <= 0:
        raise ValueError("cannot average an empty distribution")
    ranks = np.arange(array.size, dtype=np.float64)
    return float(np.dot(ranks, array / total))
