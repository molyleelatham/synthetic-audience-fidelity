"""Download GSS 2022 and reduce it to weighted subgroup distributions.

The microdata stays in ``data/raw`` (gitignored). What is committed is the
aggregate: one weighted distribution per question, overall and by sex, age
band, degree, and census region. NORC's recommended weight for the 2022
single-year file, which includes the AmeriSpeak oversample, is ``WTSSNRPS_AS``.
The codebook's printed percentages are unweighted and cover the 3,544 baseline
cases only, so they will not match these figures.
"""

from __future__ import annotations

import hashlib
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from fidelitylab.data.aggregate import factor_share, fill_joint, share_block
from fidelitylab.data.gss_items import EXCLUDED, STEM_NOTE, GssItem, gss_items
from fidelitylab.data.schema import (
    FactorSpec,
    GroundTruth,
    QuestionTruth,
    RakingDiagnostic,
    ReferenceJoint,
)
from fidelitylab.models import Option, option_key
from fidelitylab.sampling.panel import total_variation
from fidelitylab.sampling.raking import Margin, rake

GSS_2022_URL = "https://gss.norc.org/content/dam/gss/get-the-data/documents/stata/2022_stata.zip"
GSS_2022_SHA256 = "ba0bc3255ce59d5351b8e5382c81d9d29ad6275d61cf24f6f027b69ef2e97fd0"
WEIGHT = "wtssnrps_as"

SEX = {1: "male", 2: "female"}
DEGREE = {
    0: "less than high school",
    1: "high school",
    2: "associate/junior college",
    3: "bachelor's",
    4: "graduate",
}
REGION = {1: "northeast", 2: "midwest", 3: "south", 4: "west"}
AGE_BANDS: tuple[tuple[str, int, int], ...] = (
    ("18-34", 18, 34),
    ("35-49", 35, 49),
    ("50-64", 50, 64),
    ("65+", 65, 89),
)
FACTORS = ("sex", "age_band", "degree", "region")
JOINT_FACTORS = ("sex", "age_band", "region")

CITATION = (
    "Davern, Michael; Bautista, Rene; Freese, Jeremy; Herd, Pamela; and Morgan, Stephen L. "
    "General Social Survey, 2022 [machine-readable data file]. Principal Investigator, "
    "Michael Davern; Co-Principal Investigators, Rene Bautista, Jeremy Freese, Pamela Herd, "
    "and Stephen L. Morgan. NORC at the University of Chicago. Single-year file GSS2022.dta "
    "inside 2022_stata.zip from https://gss.norc.org/get-the-data/stata.html "
    f"(SHA-256 {GSS_2022_SHA256})."
)
LICENCE_NOTE = (
    "NORC distributes the GSS public-use file for research use and asks users to cite it. "
    "The file is offered as is: https://gss.norc.org/terms-and-conditions.html. "
    "This repository does not redistribute the microdata or the codebook. The committed "
    "artifact is a weighted aggregate computed from that file."
)


def ensure_dta(cache_dir: Path, zip_path: Path | None = None) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    dta = cache_dir / "GSS2022.dta"
    if dta.is_file() and zip_path is None:
        return dta
    archive = zip_path if zip_path is not None else cache_dir / "2022_stata.zip"
    if zip_path is None and not archive.is_file():
        _download(GSS_2022_URL, archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != GSS_2022_SHA256:
        raise RuntimeError(
            f"GSS zip SHA-256 is {digest}, expected the pinned {GSS_2022_SHA256}. "
            "Refusing to build ground truth from an unexpected file."
        )
    with zipfile.ZipFile(archive) as zipped:
        zipped.extract("2022/GSS2022.dta", cache_dir)
    extracted = cache_dir / "2022" / "GSS2022.dta"
    extracted.replace(dta)
    return dta


def build_ground_truth(dta_path: Path) -> GroundTruth:
    items = gss_items()
    columns = [item.variable for item in items] + [
        "age",
        "sex",
        "degree",
        "region",
        WEIGHT,
        "sample",
    ]
    frame = pd.read_stata(dta_path, columns=columns, convert_categoricals=False)
    sample = pd.read_stata(dta_path, columns=["sample"], convert_categoricals=True)
    sample_counts = {
        str(key): int(value) for key, value in sample["sample"].value_counts(dropna=False).items()
    }

    weights = frame[WEIGHT].to_numpy(dtype=float)
    sex = _map_codes(frame["sex"], SEX)
    degree = _map_codes(frame["degree"], DEGREE)
    region = _map_codes(frame["region"], REGION)
    age_band = [_age_band(value) for value in frame["age"].tolist()]
    factor_columns = {"sex": sex, "age_band": age_band, "degree": degree, "region": region}

    complete = [
        all(factor_columns[name][index] is not None for name in FACTORS)
        and _positive(weights[index])
        for index in range(len(frame))
    ]
    complete_idx = [index for index, flag in enumerate(complete) if flag]
    factor_specs: list[FactorSpec] = []
    categories = {
        "sex": tuple(SEX.values()),
        "age_band": tuple(band[0] for band in AGE_BANDS),
        "degree": tuple(DEGREE.values()),
        "region": tuple(REGION.values()),
    }
    for name in FACTORS:
        labels = [factor_columns[name][index] for index in complete_idx]
        complete_weights = [float(weights[index]) for index in complete_idx]
        shares, n_rows = factor_share(labels, complete_weights, categories[name])
        factor_specs.append(
            FactorSpec(
                name=name,
                categories=list(categories[name]),
                weighted_share=shares,
                n_unweighted=n_rows,
            )
        )

    joint_categories = [categories[name] for name in JOINT_FACTORS]
    joint_shape = tuple(len(levels) for levels in joint_categories)
    joint_index = {
        name: {level: pos for pos, level in enumerate(categories[name])} for name in JOINT_FACTORS
    }
    indices = []
    joint_weights = []
    for index in complete_idx:
        indices.append(
            tuple(joint_index[name][factor_columns[name][index]] for name in JOINT_FACTORS)
        )
        joint_weights.append(float(weights[index]))
    mass, joint_n = fill_joint(indices, joint_weights, joint_shape)

    margins = [spec.as_margin() for spec in factor_specs]
    fitted = rake(margins)
    three = _three_way_margins(margins)
    independent = rake(three)
    tv = total_variation(independent.weights, mass)

    questions: list[QuestionTruth] = []
    for item in items:
        questions.append(
            _question_truth(
                item,
                frame[item.variable].tolist(),
                weights,
                factor_columns,
            )
        )

    age_missing = int(pd.isna(frame["age"]).sum())
    return GroundTruth(
        metadata={
            "source": "GSS 2022 single-year cross-section",
            "url": GSS_2022_URL,
            "sha256": GSS_2022_SHA256,
            "dta": dta_path.name,
            "weight": WEIGHT,
            "weight_reason": (
                "The 2022 single-year file includes the AmeriSpeak oversample. "
                "The codebook recommends WTSSNRPS_AS for that combined file."
            ),
            "citation": CITATION,
            "licence_note": LICENCE_NOTE,
            "stem_note": STEM_NOTE,
            "excluded": EXCLUDED,
            "n_rows": int(len(frame)),
            "n_complete_demographics": len(complete_idx),
            "age_missing": age_missing,
            "sample_counts": sample_counts,
            "factors": list(FACTORS),
        },
        factors=factor_specs,
        reference_joint=ReferenceJoint(
            factors=list(JOINT_FACTORS),
            categories={name: list(categories[name]) for name in JOINT_FACTORS},
            weighted_mass=[float(value) for value in mass.ravel(order="C")],
            shape=list(joint_shape),
            n_unweighted=joint_n,
        ),
        raking_diagnostic=RakingDiagnostic(
            four_way_converged=fitted.converged,
            four_way_iterations=fitted.iterations,
            four_way_max_abs_error=fitted.max_abs_error,
            sex_age_region_independence_tv=tv,
            sex_age_region_n=joint_n,
        ),
        questions=questions,
    )


def _question_truth(
    item: GssItem,
    raw_codes: list[object],
    weights: np.ndarray,
    factor_columns: dict[str, list[str | None]],
) -> QuestionTruth:
    code_to_label = {option.code: option.label for option in item.options}
    labels: list[str | None] = []
    for value in raw_codes:
        if _missing(value):
            labels.append(None)
            continue
        labels.append(code_to_label.get(int(value)))
    options = [option.label for option in item.options]
    overall = share_block(labels, weights.tolist(), options)
    if overall is None:
        raise RuntimeError(f"{item.variable} has no valid weighted responses")
    by_factor: dict[str, dict[str, object]] = {}
    for name, column in factor_columns.items():
        levels: dict[str, object] = {}
        for level in sorted({value for value in column if value is not None}):
            subset_labels = [
                label for label, group in zip(labels, column, strict=True) if group == level
            ]
            subset_weights = [
                float(weight)
                for weight, group in zip(weights.tolist(), column, strict=True)
                if group == level
            ]
            block = share_block(subset_labels, subset_weights, options)
            if block is not None:
                levels[level] = block
        by_factor[name] = levels
    return QuestionTruth(
        id=item.variable,
        text=item.text,
        topic=item.topic,
        options=[
            Option(key=option_key(index), label=option.label, code=option.code)
            for index, option in enumerate(item.options)
        ],
        overall=overall,
        by_factor=by_factor,  # type: ignore[arg-type]
    )


def _three_way_margins(margins: list[Margin]) -> list[Margin]:
    wanted = set(JOINT_FACTORS)
    return [margin for margin in margins if margin.name in wanted]


def _map_codes(series: pd.Series, mapping: dict[int, str]) -> list[str | None]:
    mapped: list[str | None] = []
    for value in series.tolist():
        if _missing(value):
            mapped.append(None)
            continue
        mapped.append(mapping.get(int(value)))
    return mapped


def _age_band(value: object) -> str | None:
    if _missing(value):
        return None
    age = int(value)
    for label, low, high in AGE_BANDS:
        if low <= age <= high:
            return label
    return None


def _missing(value: object) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except TypeError:
        return False


def _positive(value: float) -> bool:
    if _missing(value):
        return False
    return float(value) > 0


def _download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".partial")
    request = urllib.request.Request(url, headers={"User-Agent": "fidelitylab/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response, temporary.open("wb") as handle:
        handle.write(response.read())
    temporary.replace(destination)
