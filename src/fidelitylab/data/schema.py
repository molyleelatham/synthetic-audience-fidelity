"""On-disk shape of the GSS benchmark artifact."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from fidelitylab.models import Option, Question
from fidelitylab.sampling.raking import Margin


class ShareBlock(BaseModel):
    model_config = ConfigDict(frozen=True)

    labels: list[str]
    weighted_share: list[float]
    unweighted_counts: list[int]
    n_unweighted: int
    weight_sum: float
    kish_ess: float

    @model_validator(mode="after")
    def _check(self) -> ShareBlock:
        width = len(self.labels)
        if len(self.weighted_share) != width or len(self.unweighted_counts) != width:
            raise ValueError("share block fields differ in length")
        if sum(self.unweighted_counts) != self.n_unweighted:
            raise ValueError("unweighted counts do not sum to n")
        if self.n_unweighted < 1 or self.weight_sum <= 0:
            raise ValueError("share block is empty")
        total = float(sum(self.weighted_share))
        if abs(total - 1.0) > 1e-5:
            raise ValueError(f"weighted shares sum to {total}")
        if any(share < -1e-12 for share in self.weighted_share):
            raise ValueError("negative share")
        return self


class QuestionTruth(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    text: str
    topic: str
    options: list[Option]
    overall: ShareBlock
    by_factor: dict[str, dict[str, ShareBlock]]

    def as_question(self) -> Question:
        return Question(
            id=self.id,
            text=self.text,
            topic=self.topic,
            options=tuple(self.options),
        )


class FactorSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    categories: list[str]
    weighted_share: list[float]
    n_unweighted: int

    def as_margin(self) -> Margin:
        shares = list(self.weighted_share)
        total = float(sum(shares))
        if total <= 0:
            raise ValueError(f"{self.name} margin is empty")
        normalised = tuple(share / total for share in shares)
        return Margin(name=self.name, categories=tuple(self.categories), targets=normalised)


class ReferenceJoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    factors: list[str]
    categories: dict[str, list[str]]
    weighted_mass: list[float]
    shape: list[int]
    n_unweighted: int

    @model_validator(mode="after")
    def _check(self) -> ReferenceJoint:
        expected = 1
        for size in self.shape:
            expected *= size
        if len(self.weighted_mass) != expected:
            raise ValueError("reference joint does not match its shape")
        total = float(sum(self.weighted_mass))
        if abs(total - 1.0) > 1e-5:
            raise ValueError(f"reference joint sums to {total}")
        return self


class RakingDiagnostic(BaseModel):
    model_config = ConfigDict(frozen=True)

    four_way_converged: bool
    four_way_iterations: int
    four_way_max_abs_error: float
    sex_age_region_independence_tv: float
    sex_age_region_n: int


class GroundTruth(BaseModel):
    metadata: dict[str, Any] = Field(default_factory=dict)
    factors: list[FactorSpec]
    reference_joint: ReferenceJoint
    raking_diagnostic: RakingDiagnostic
    questions: list[QuestionTruth]

    def margins(self) -> list[Margin]:
        return [factor.as_margin() for factor in self.factors]
