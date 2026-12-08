"""The committed GSS aggregate is a real reduction of GSS2022.dta, not a sketch."""

from __future__ import annotations

from pathlib import Path

import pytest

from fidelitylab.data.schema import GroundTruth

ROOT = Path(__file__).resolve().parents[1]
TRUTH = ROOT / "data" / "processed" / "gss2022_ground_truth.json"


def test_committed_gss_aggregate_matches_the_pinned_reduction() -> None:
    assert TRUTH.is_file(), "run `make prepare` so the GSS aggregate is committed"
    truth = GroundTruth.model_validate_json(TRUTH.read_text(encoding="utf-8"))
    assert truth.metadata["weight"] == "wtssnrps_as"
    assert truth.metadata["n_rows"] == 4149
    assert truth.metadata["n_complete_demographics"] == 3884
    assert truth.metadata["sha256"] == (
        "ba0bc3255ce59d5351b8e5382c81d9d29ad6275d61cf24f6f027b69ef2e97fd0"
    )
    assert len(truth.questions) == 29
    assert [question.id for question in truth.questions].count("trust") == 0
    happy = next(question for question in truth.questions if question.id == "happy")
    assert [option.label for option in happy.options] == [
        "Very happy",
        "Pretty happy",
        "Not too happy",
    ]
    # Weighted shares from WTSSNRPS_AS on the 2022 single-year file, AmeriSpeak included.
    # The codebook's 22.1 / 55.2 / 22.7 figures are unweighted baseline cases only.
    assert happy.overall.weighted_share == pytest.approx(
        [0.23213844544375847, 0.5516905176373281, 0.21617103691891346]
    )
    assert happy.overall.n_unweighted == 4122
    assert truth.raking_diagnostic.four_way_converged
    assert truth.raking_diagnostic.four_way_max_abs_error < 1e-12
    assert truth.raking_diagnostic.sex_age_region_independence_tv == pytest.approx(
        0.04919235257740341
    )
    for question in truth.questions:
        assert question.overall.n_unweighted >= 1000
        assert sum(question.overall.weighted_share) == pytest.approx(1.0)
