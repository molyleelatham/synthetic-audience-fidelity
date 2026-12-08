"""Weighted shares, Kish effective sample size, and a flat joint.

No survey-specific logic lives here, so the arithmetic can be tested without
the GSS file.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from fidelitylab.data.schema import ShareBlock

FloatArray = NDArray[np.float64]


def share_block(
    labels: Sequence[str | None],
    weights: Sequence[float],
    options: Sequence[str],
) -> ShareBlock | None:
    if len(labels) != len(weights):
        raise ValueError("labels and weights differ in length")
    option_list = list(options)
    allowed = set(option_list)
    chosen_labels: list[str] = []
    chosen_weights: list[float] = []
    for label, weight in zip(labels, weights, strict=True):
        if label is None or label not in allowed:
            continue
        if not np.isfinite(weight) or weight <= 0:
            continue
        chosen_labels.append(label)
        chosen_weights.append(float(weight))
    if not chosen_labels:
        return None
    weight_arr = np.asarray(chosen_weights, dtype=np.float64)
    counts: list[int] = []
    weighted: list[float] = []
    for option in option_list:
        mask = np.fromiter(
            (label == option for label in chosen_labels), dtype=np.bool_, count=len(chosen_labels)
        )
        counts.append(int(mask.sum()))
        weighted.append(float(weight_arr[mask].sum()))
    total = float(sum(weighted))
    if total <= 0:
        return None
    sum_squares = float(np.dot(weight_arr, weight_arr))
    ess = (total * total / sum_squares) if sum_squares > 0 else 0.0
    return ShareBlock(
        labels=option_list,
        weighted_share=[value / total for value in weighted],
        unweighted_counts=counts,
        n_unweighted=len(chosen_labels),
        weight_sum=total,
        kish_ess=ess,
    )


def factor_share(
    labels: Sequence[str | None],
    weights: Sequence[float],
    categories: Sequence[str],
) -> tuple[list[float], int]:
    """Weighted distribution over ``categories`` using rows whose label is in that set."""
    block = share_block(labels, weights, categories)
    if block is None:
        raise ValueError("factor has no weighted rows")
    return block.weighted_share, block.n_unweighted


def fill_joint(
    indices: Sequence[tuple[int, ...]],
    weights: Sequence[float],
    shape: tuple[int, ...],
) -> tuple[FloatArray, int]:
    """Sum weights into a joint. Returns the normalised mass and the row count."""
    if len(indices) != len(weights):
        raise ValueError("indices and weights differ in length")
    mass = np.zeros(shape, dtype=np.float64)
    used = 0
    for index, weight in zip(indices, weights, strict=True):
        if weight <= 0:
            continue
        mass[index] += weight
        used += 1
    total = float(mass.sum())
    if total <= 0 or used == 0:
        raise ValueError("joint has no mass")
    return mass / total, used
