from __future__ import annotations

from pathlib import Path

import pytest

from fidelitylab.data.aggregate import factor_share, fill_joint, share_block
from fidelitylab.data.gss_items import EXCLUDED, gss_items
from fidelitylab.data.ons import sample_uk_panel

ROOT = Path(__file__).resolve().parents[1]


def test_share_block_weights_and_drops_missing() -> None:
    block = share_block(
        ["A", "A", None, "B", "B"],
        [1.0, 1.0, 5.0, 3.0, float("nan")],
        ["A", "B"],
    )
    assert block is not None
    assert block.unweighted_counts == [2, 1]
    assert block.n_unweighted == 3
    assert block.weighted_share[0] == pytest.approx(2 / 5)
    assert block.weighted_share[1] == pytest.approx(3 / 5)
    # Kish ESS for weights 1, 1, 3 is 25 / 11.
    assert block.kish_ess == pytest.approx(25 / 11)


def test_factor_share_and_joint() -> None:
    shares, n_rows = factor_share(["m", "m", "f"], [1.0, 1.0, 2.0], ["m", "f"])
    assert n_rows == 3
    assert shares == pytest.approx([0.5, 0.5])
    mass, used = fill_joint([(0, 0), (0, 1), (1, 1)], [1.0, 1.0, 2.0], (2, 2))
    assert used == 3
    assert mass[0, 0] == pytest.approx(0.25)
    assert mass[1, 1] == pytest.approx(0.5)
    assert float(mass.sum()) == pytest.approx(1.0)


def test_item_list_is_the_benchmark_subset() -> None:
    items = gss_items()
    names = [item.variable for item in items]
    assert len(items) == 29
    assert len(names) == len(set(names))
    assert "happy" in names
    assert "trust" not in names
    assert set(EXCLUDED) == {"trust", "helpful", "fair"}
    for item in items:
        codes = [option.code for option in item.options]
        assert codes == sorted(codes)
        assert len(codes) == len(set(codes))
        assert len(item.text) > 40


def test_uk_panel_matches_census_margins_and_keeps_the_cross_tab() -> None:
    panel = sample_uk_panel(
        age_sex_region_csv=ROOT / "data" / "ons" / "census2021-ts009-rgn.csv",
        tenure_csv=ROOT / "data" / "ons" / "census2021-ts054-rgn.csv",
        n=4000,
        seed=5,
    )
    assert panel.diagnostics["ipf_from_uniform_converged"] is True
    assert panel.diagnostics["ipf_from_uniform_max_abs_error"] < 1e-8
    # Published cross-tab is not the independence joint. This is the point of raking from marginals only.
    assert panel.diagnostics["independence_tv"] > 0.01
    assert panel.diagnostics["n_adults"] > 40_000_000
    assert panel.diagnostics["sample_max_abs_error"] < 0.03
    regions = {persona.attributes["region"] for persona in panel.personas}
    assert "London" in regions
    assert "Wales" in regions
    tenures = {persona.attributes["tenure"] for persona in panel.personas}
    assert "Owns outright" in tenures
    ages = [persona.attributes["age_band"] for persona in panel.personas]
    assert set(ages) <= {"18-34", "35-49", "50-64", "65+"}
    # The seeded joint is a real cross-tab times a tenure margin, so the tenure
    # margin of the sample should move toward the household target.
    outright = sum(persona.attributes["tenure"] == "Owns outright" for persona in panel.personas)
    assert outright / len(panel.personas) == pytest.approx(
        dict(
            zip(
                panel.margins[3].categories,
                panel.margins[3].targets,
                strict=True,
            )
        )["Owns outright"],
        abs=0.03,
    )
