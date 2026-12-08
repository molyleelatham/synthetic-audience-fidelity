"""England and Wales Census 2021 targets for the client panel.

TS009 (sex by single year of age, region) is a person count. TS054 (tenure,
region) is a household count. The panel keeps the published sex × age-band ×
region joint and crosses it with the national household tenure margin. That
preserves the census cross-tab and matches every one-way margin. It does not
know how tenure varies with age: younger adults rent more than the household
margin says. The independence total variation, from raking the same one-way
margins out of a uniform seed, is how far a marginal-only panel would sit from
the published cross-tab.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from fidelitylab.models import Persona
from fidelitylab.sampling.panel import achieved_margin_error, sample_personas, total_variation
from fidelitylab.sampling.raking import Margin, rake

FloatArray = NDArray[np.float64]

SEXES = ("female", "male")
AGE_BANDS: tuple[tuple[str, tuple[int, ...]], ...] = (
    ("18-34", tuple(range(18, 35))),
    ("35-49", tuple(range(35, 50))),
    ("50-64", tuple(range(50, 65))),
    ("65+", tuple(range(65, 90)) + (90,)),
)
EXPECTED_REGIONS = (
    "North East",
    "North West",
    "Yorkshire and The Humber",
    "East Midlands",
    "West Midlands",
    "East",
    "London",
    "South East",
    "South West",
    "Wales",
)
TENURE: tuple[tuple[str, str], ...] = (
    ("Owns outright", "Tenure of household: Owned: Owns outright"),
    ("Owns with a mortgage or loan", "Tenure of household: Owned: Owns with a mortgage or loan"),
    ("Shared ownership", "Tenure of household: Shared ownership"),
    ("Social rented", "Tenure of household: Social rented"),
    ("Private rented", "Tenure of household: Private rented"),
    ("Lives rent free", "Tenure of household: Lives rent free"),
)
HOUSEHOLDS = "Tenure of household: Total: All households"

TENURE_NOTE = (
    "Tenure is the Census 2021 household distribution (TS054), not a count of adults. "
    "It is applied independently of age, sex, and region. Age × sex × region is the "
    "published person cross-tab (TS009) for usual residents aged 18 and over. "
    "'East' is the East of England region."
)


@dataclass(frozen=True)
class UkPanel:
    personas: list[Persona]
    margins: list[Margin]
    diagnostics: dict[str, Any]


def sample_uk_panel(
    *,
    age_sex_region_csv: Path,
    tenure_csv: Path,
    n: int,
    seed: int,
) -> UkPanel:
    counts, regions = _age_sex_region(age_sex_region_csv)
    tenure_counts = _tenure(tenure_csv, regions)
    n_adults = int(counts.sum())
    n_households = int(sum(tenure_counts.values()))
    sex_totals = counts.sum(axis=(1, 2))
    age_totals = counts.sum(axis=(0, 2))
    region_totals = counts.sum(axis=(0, 1))
    tenure_totals = np.array([tenure_counts[label] for label, _column in TENURE], dtype=np.float64)
    margins = [
        _margin("sex", SEXES, sex_totals),
        _margin("age_band", tuple(band for band, _ages in AGE_BANDS), age_totals),
        _margin("region", tuple(regions), region_totals),
        _margin("tenure", tuple(label for label, _column in TENURE), tenure_totals),
    ]
    joint3 = counts / float(counts.sum())
    tenure_share = tenure_totals / float(tenure_totals.sum())
    joint4 = joint3[:, :, :, None] * tenure_share.reshape((1, 1, 1, -1))
    independent = _outer(margins[0], margins[1], margins[2])
    uniform_fit = rake(margins)
    personas = sample_personas(joint4, margins, n=n, seed=seed, id_prefix=f"uk-s{seed}-")
    sample_error = achieved_margin_error(personas, margins)
    diagnostics: dict[str, Any] = {
        "population": "England and Wales usual residents aged 18+, Census 2021",
        "sources": {
            "age_sex_region": "ONS Census 2021 TS009 via Nomis census2021-ts009-rgn.csv",
            "tenure": "ONS Census 2021 TS054 via Nomis census2021-ts054-rgn.csv",
            "licence": "Open Government Licence v3.0. Contains public sector information licensed under the Open Government Licence v3.0.",
        },
        "n_adults": n_adults,
        "n_households": n_households,
        "n_personas": n,
        "seed": seed,
        "independence_tv": total_variation(independent, joint3),
        "ipf_from_uniform_converged": uniform_fit.converged,
        "ipf_from_uniform_max_abs_error": uniform_fit.max_abs_error,
        "sample_margin_error": sample_error,
        "sample_max_abs_error": max(sample_error.values()),
        "tenure_note": TENURE_NOTE,
        "panel": (
            "Personas are drawn from the census sex × age-band × region joint, "
            "crossed with the national household tenure margin."
        ),
    }
    return UkPanel(personas=personas, margins=margins, diagnostics=diagnostics)


def _margin(name: str, categories: tuple[str, ...], totals: FloatArray) -> Margin:
    total = float(totals.sum())
    if total <= 0:
        raise ValueError(f"{name} totals are empty")
    shares = tuple(float(value) / total for value in totals)
    return Margin(name=name, categories=categories, targets=shares)


def _outer(sex: Margin, age: Margin, region: Margin) -> FloatArray:
    sex_p = np.asarray(sex.targets, dtype=np.float64)
    age_p = np.asarray(age.targets, dtype=np.float64)
    region_p = np.asarray(region.targets, dtype=np.float64)
    return sex_p[:, None, None] * age_p[None, :, None] * region_p[None, None, :]


def _age_sex_region(path: Path) -> tuple[FloatArray, list[str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"{path} has no rows")
    regions = [row["geography"].strip() for row in rows]
    if tuple(regions) != EXPECTED_REGIONS:
        raise ValueError(f"unexpected census regions: {regions}")
    counts = np.zeros((len(SEXES), len(AGE_BANDS), len(regions)), dtype=np.float64)
    header = rows[0].keys()
    for region_index, row in enumerate(rows):
        for sex_index, sex in enumerate(SEXES):
            for band_index, (_label, ages) in enumerate(AGE_BANDS):
                total = 0
                for age in ages:
                    column = _age_column(sex, age)
                    if column not in header:
                        raise ValueError(f"TS009 is missing {column}")
                    total += int(row[column])
                counts[sex_index, band_index, region_index] = total
    if float(counts.sum()) <= 0:
        raise ValueError("census age × sex × region table is empty")
    return counts, regions


def _tenure(path: Path, regions: list[str]) -> dict[str, int]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    by_region = {row["geography"].strip(): row for row in rows}
    missing = [region for region in regions if region not in by_region]
    if missing:
        raise ValueError(f"tenure file is missing regions: {missing}")
    totals = dict.fromkeys((label for label, _column in TENURE), 0)
    households = 0
    parts = 0
    for region in regions:
        row = by_region[region]
        households += int(row[HOUSEHOLDS])
        for label, column in TENURE:
            value = int(row[column])
            totals[label] += value
            parts += value
    if parts != households:
        raise ValueError(
            f"tenure parts sum to {parts}, household total is {households}. "
            "The column selection is not a partition."
        )
    return totals


def _age_column(sex: str, age: int) -> str:
    sex_label = "Female" if sex == "female" else "Male"
    if age >= 90:
        age_label = "Aged 90 years and over"
    else:
        age_label = f"Aged {age} years"
    return f"Sex: {sex_label}; Age: {age_label}; measures: Value"
