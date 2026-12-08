from __future__ import annotations

import numpy as np
import pytest
from scipy.stats import entropy, wasserstein_distance

from fidelitylab.metrics.distances import js_divergence, normalized_wasserstein, wasserstein_ordinal
from fidelitylab.metrics.steerability import compare_subgroup_means, pearson


def test_wasserstein_known_values() -> None:
    assert wasserstein_ordinal(np.array([1.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0])) == 0.0
    assert wasserstein_ordinal(
        np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    ) == pytest.approx(2.0)
    # CDFs [0.5, 1] and [0, 0.5]; gap sum is 1.
    assert wasserstein_ordinal(
        np.array([0.5, 0.5, 0.0]), np.array([0.0, 0.5, 0.5])
    ) == pytest.approx(1.0)
    # CDFs [0.2, 0.7] and [0.1, 0.3]; gap sum is 0.5.
    left = np.array([0.2, 0.5, 0.3])
    right = np.array([0.1, 0.2, 0.7])
    assert wasserstein_ordinal(left, right) == pytest.approx(0.5)
    ranks = np.arange(3)
    assert wasserstein_ordinal(left, right) == pytest.approx(
        wasserstein_distance(ranks, ranks, left, right)
    )
    assert normalized_wasserstein(
        np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    ) == pytest.approx(1.0)


def test_js_known_values() -> None:
    same = np.array([0.2, 0.3, 0.5])
    assert js_divergence(same, same) == pytest.approx(0.0)
    # Point masses: each KL against the midpoint is 1 bit, so JS is 1.
    assert js_divergence(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == pytest.approx(1.0)
    left = np.array([0.2, 0.5, 0.3])
    right = np.array([0.1, 0.2, 0.7])
    mixture = 0.5 * (left + right)
    expected = 0.5 * entropy(left, mixture, base=2) + 0.5 * entropy(right, mixture, base=2)
    assert js_divergence(left, right) == pytest.approx(expected)


def test_js_ignores_a_shared_empty_bin() -> None:
    assert js_divergence(np.array([0.5, 0.5, 0.0]), np.array([0.25, 0.75, 0.0])) == pytest.approx(
        js_divergence(np.array([0.5, 0.5]), np.array([0.25, 0.75]))
    )


def test_steerability_detects_direction() -> None:
    real = {"young": 1.0, "mid": 2.0, "old": 3.0}
    aligned = compare_subgroup_means(real, {"young": 0.0, "mid": 1.0, "old": 2.0})
    reversed_means = compare_subgroup_means(real, {"young": 3.0, "mid": 2.0, "old": 1.0})
    flat = compare_subgroup_means(real, {"young": 1.5, "mid": 1.5, "old": 1.5})
    assert aligned.correlation == pytest.approx(1.0)
    assert aligned.sign_agreement == pytest.approx(1.0)
    assert reversed_means.correlation == pytest.approx(-1.0)
    assert reversed_means.sign_agreement == pytest.approx(0.0)
    assert flat.correlation is None
    assert flat.sign_agreement == pytest.approx(0.0)
    assert pearson(np.array([1.0, 1.0, 1.0]), np.array([0.0, 1.0, 2.0])) is None


def test_steerability_needs_three_groups() -> None:
    result = compare_subgroup_means({"a": 1.0, "b": 2.0}, {"a": 0.0, "b": 1.0})
    assert result.correlation is None
    assert result.n_groups == 2
