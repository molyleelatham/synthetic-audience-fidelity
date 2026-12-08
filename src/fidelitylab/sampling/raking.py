"""Iterative proportional fitting (raking).

Given a positive seed joint and target one-way margins, IPF rescales cells
until every margin matches. Two facts the rest of the lab relies on:

* A uniform seed has odds ratios of 1, and two-way IPF preserves odds ratios,
  so raking a uniform seed returns the independence joint (the outer product
  of the target margins). Matching marginals does not recover dependence.
* A structural zero in the seed stays zero. If a target margin puts mass on a
  category the seed cannot reach, fitting is refused rather than silently
  dropping that mass.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, model_validator

FloatArray = NDArray[np.float64]


class Margin(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    categories: tuple[str, ...]
    targets: tuple[float, ...]

    @model_validator(mode="after")
    def _check(self) -> Margin:
        if not self.categories:
            raise ValueError(f"{self.name}: no categories")
        if len(self.categories) != len(self.targets):
            raise ValueError(f"{self.name}: categories and targets differ in length")
        if len(set(self.categories)) != len(self.categories):
            raise ValueError(f"{self.name}: duplicate categories")
        if any(target < 0 for target in self.targets):
            raise ValueError(f"{self.name}: negative target")
        total = float(sum(self.targets))
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"{self.name}: targets sum to {total}, not 1")
        return self


class RakeError(ValueError):
    """The targets are not reachable from this seed."""


@dataclass(frozen=True)
class RakeResult:
    names: tuple[str, ...]
    categories: tuple[tuple[str, ...], ...]
    weights: FloatArray
    iterations: int
    converged: bool
    max_abs_error: float
    per_margin_max_abs_error: dict[str, float]


def rake(
    margins: list[Margin],
    *,
    seed_weights: FloatArray | None = None,
    max_iter: int = 1000,
    tol: float = 1e-10,
) -> RakeResult:
    if not margins:
        raise RakeError("raking needs at least one margin")
    if max_iter < 1:
        raise RakeError("max_iter must be positive")
    shape = tuple(len(margin.categories) for margin in margins)
    weights = _initial_weights(shape, seed_weights)
    targets = [np.asarray(margin.targets, dtype=np.float64) for margin in margins]

    converged = False
    iterations = 0
    max_abs = float("inf")
    per_margin: dict[str, float] = {}
    while iterations < max_iter:
        iterations += 1
        for axis, target in enumerate(targets):
            current = _margin(weights, axis)
            if np.any((target > 0) & (current <= 0)):
                name = margins[axis].name
                raise RakeError(f"margin {name!r} puts mass on a category the seed cannot reach")
            scale = np.zeros_like(target)
            positive = current > 0
            scale[positive] = target[positive] / current[positive]
            reshape = [1] * weights.ndim
            reshape[axis] = scale.shape[0]
            weights = weights * scale.reshape(reshape)
        per_margin = {}
        max_abs = 0.0
        for axis, margin in enumerate(margins):
            current = _margin(weights, axis)
            err = float(np.max(np.abs(current - targets[axis])))
            per_margin[margin.name] = err
            max_abs = max(max_abs, err)
        if max_abs <= tol:
            converged = True
            break

    total = float(weights.sum())
    if total <= 0:
        raise RakeError("raking produced an empty joint")
    weights = np.asarray(weights / total, dtype=np.float64)
    per_margin = {}
    max_abs = 0.0
    for axis, margin in enumerate(margins):
        current = _margin(weights, axis)
        err = float(np.max(np.abs(current - targets[axis])))
        per_margin[margin.name] = err
        max_abs = max(max_abs, err)
    return RakeResult(
        names=tuple(margin.name for margin in margins),
        categories=tuple(margin.categories for margin in margins),
        weights=weights,
        iterations=iterations,
        converged=converged and max_abs <= tol,
        max_abs_error=max_abs,
        per_margin_max_abs_error=per_margin,
    )


def _initial_weights(shape: tuple[int, ...], seed_weights: FloatArray | None) -> FloatArray:
    if seed_weights is None:
        weights = np.ones(shape, dtype=np.float64)
        weights /= float(weights.size)
        return weights
    weights = np.array(seed_weights, dtype=np.float64, copy=True)
    if weights.shape != shape:
        raise RakeError(f"seed shape {weights.shape} does not match margins {shape}")
    if np.any(weights < 0):
        raise RakeError("seed weights must be non-negative")
    total = float(weights.sum())
    if total <= 0:
        raise RakeError("seed weights sum to zero")
    return weights / total


def _margin(weights: FloatArray, axis: int) -> FloatArray:
    reduce_axes = tuple(index for index in range(weights.ndim) if index != axis)
    if not reduce_axes:
        return np.asarray(weights, dtype=np.float64)
    return np.asarray(weights.sum(axis=reduce_axes), dtype=np.float64)
