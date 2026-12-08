from __future__ import annotations

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from fidelitylab.sampling.panel import achieved_margin_error, sample_personas, total_variation
from fidelitylab.sampling.raking import Margin, RakeError, rake


def _margin(name: str, targets: tuple[float, ...]) -> Margin:
    categories = tuple(f"{name}{index}" for index in range(len(targets)))
    return Margin(name=name, categories=categories, targets=targets)


def test_uniform_seed_is_independence() -> None:
    margins = [_margin("row", (0.3, 0.7)), _margin("col", (0.25, 0.75))]
    result = rake(margins)
    expected = np.outer(margins[0].targets, margins[1].targets)
    assert result.converged
    assert result.max_abs_error < 1e-10
    assert np.allclose(result.weights, expected)


def test_two_way_ipf_preserves_odds_ratio() -> None:
    seed = np.array([[1.0, 4.0], [3.0, 2.0]])
    margins = [_margin("row", (0.3, 0.7)), _margin("col", (0.25, 0.75))]
    result = rake(margins, seed_weights=seed)
    fitted = result.weights
    seed_odds = (seed[0, 0] * seed[1, 1]) / (seed[0, 1] * seed[1, 0])
    fitted_odds = (fitted[0, 0] * fitted[1, 1]) / (fitted[0, 1] * fitted[1, 0])
    assert result.converged
    assert fitted_odds == pytest.approx(seed_odds)
    assert result.max_abs_error < 1e-8


def test_zero_target_stays_empty() -> None:
    margins = [_margin("row", (0.0, 1.0)), _margin("col", (0.4, 0.6))]
    result = rake(margins)
    assert result.converged
    assert np.allclose(result.weights[0], 0.0)
    assert result.weights[1].sum() == pytest.approx(1.0)


def test_structural_zero_that_cannot_meet_the_target_does_not_pretend() -> None:
    seed = np.array([[0.0, 1.0], [1.0, 1.0]])
    margins = [_margin("row", (0.5, 0.5)), _margin("col", (0.5, 0.5))]
    result = rake(margins, seed_weights=seed, max_iter=30)
    assert result.converged is False
    assert result.max_abs_error > 1e-3


def test_unreachable_margin_raises() -> None:
    seed = np.array([[0.0, 0.0], [1.0, 1.0]])
    margins = [_margin("row", (0.2, 0.8)), _margin("col", (0.5, 0.5))]
    with pytest.raises(RakeError):
        rake(margins, seed_weights=seed)


def test_targets_must_be_a_distribution() -> None:
    with pytest.raises(ValueError):
        _margin("row", (0.2, 0.2))


def test_sample_is_reproducible_and_tracks_the_margin() -> None:
    margins = [
        _margin("sex", (0.48, 0.52)),
        _margin("age", (0.25, 0.25, 0.25, 0.25)),
    ]
    fitted = rake(margins)
    first = sample_personas(fitted.weights, margins, n=20, seed=11, id_prefix="p-")
    second = sample_personas(fitted.weights, margins, n=20, seed=11, id_prefix="p-")
    assert [persona.attributes for persona in first] == [persona.attributes for persona in second]
    large = sample_personas(fitted.weights, margins, n=20000, seed=3, id_prefix="p-")
    errors = achieved_margin_error(large, margins)
    assert max(errors.values()) < 0.02


def test_total_variation_known_value() -> None:
    left = np.array([0.5, 0.5])
    right = np.array([1.0, 0.0])
    # Half of L1 = 0.5 * (|0.5-1| + |0.5-0|) = 0.5.
    assert total_variation(left, right) == pytest.approx(0.5)


@given(data=st.data())
@settings(max_examples=25, deadline=None)
def test_ipf_matches_random_positive_margins(data: st.DataObject) -> None:
    n_dims = data.draw(st.integers(min_value=1, max_value=3))
    margins: list[Margin] = []
    for dim in range(n_dims):
        width = data.draw(st.integers(min_value=2, max_value=4))
        raw = [
            data.draw(
                st.floats(min_value=0.05, max_value=1.0, allow_nan=False, allow_infinity=False)
            )
            for _ in range(width)
        ]
        total = sum(raw)
        targets = tuple(value / total for value in raw)
        margins.append(
            Margin(
                name=f"m{dim}",
                categories=tuple(f"d{dim}c{index}" for index in range(width)),
                targets=targets,
            )
        )
    result = rake(margins, tol=1e-9, max_iter=400)
    assert result.converged
    assert result.max_abs_error < 1e-7
    assert float(result.weights.sum()) == pytest.approx(1.0)
