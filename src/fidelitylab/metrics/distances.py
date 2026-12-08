"""Distributional distances on a shared, ordered answer scale.

Wasserstein-1 on ranks ``0 .. K-1`` with ground distance ``|i - j|`` collapses
to the L1 distance between cumulative distribution functions::

    W1(p, q) = sum_{i=0}^{K-2} |F_p(i) - F_q(i)|

The last CDF entry is 1 on both sides, so it contributes nothing. Dividing by
``K - 1`` puts binary and longer scales on a common ``[0, 1]`` range; the raw
value is what the reports quote, because it stays in option-steps.

Jensen-Shannon is the base-2 form, so identical distributions score 0 and a
pair of point masses on different options scores 1. Empty bins are handled by
the convention ``0 log 0 = 0``. In JS the mixture ``m`` is zero only where both
inputs are zero, so the ratio stays finite wherever the numerator is positive.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


def _normalise(values: FloatArray) -> FloatArray:
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 1:
        raise ValueError("distributions must be one-dimensional")
    if np.any(array < 0):
        raise ValueError("distributions must be non-negative")
    total = float(array.sum())
    if total <= 0:
        raise ValueError("distribution has no mass")
    return array / total


def wasserstein_ordinal(left: FloatArray, right: FloatArray) -> float:
    left_p = _normalise(left)
    right_p = _normalise(right)
    if left_p.shape != right_p.shape:
        raise ValueError("distributions have different support")
    if left_p.size < 2:
        return 0.0
    cdf_gap = np.cumsum(left_p)[:-1] - np.cumsum(right_p)[:-1]
    return float(np.abs(cdf_gap).sum())


def normalized_wasserstein(left: FloatArray, right: FloatArray) -> float:
    width = int(max(int(left.shape[0]), int(right.shape[0])) - 1)
    if width <= 0:
        return 0.0
    return float(wasserstein_ordinal(left, right) / width)


def js_divergence(left: FloatArray, right: FloatArray) -> float:
    left_p = _normalise(left)
    right_p = _normalise(right)
    if left_p.shape != right_p.shape:
        raise ValueError("distributions have different support")
    mixture = 0.5 * (left_p + right_p)
    return 0.5 * _kl_base2(left_p, mixture) + 0.5 * _kl_base2(right_p, mixture)


def _kl_base2(source: FloatArray, target: FloatArray) -> float:
    mask = source > 0
    ratio = source[mask] / target[mask]
    return float(np.sum(source[mask] * np.log2(ratio)))
