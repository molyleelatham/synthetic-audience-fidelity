"""Which message leads, and whether the lead survives a persona bootstrap."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict

from fidelitylab.models import Persona
from fidelitylab.report.brief import Message, Outcome

FloatArray = NDArray[np.float64]


class SegmentCall(BaseModel):
    model_config = ConfigDict(frozen=True)

    segment: str
    level: str
    n: int
    n_answered: int
    means: dict[str, float]
    positive_shares: dict[str, float]
    leader: str | None
    runner_up: str | None
    gap: float | None
    gap_low: float | None
    gap_high: float | None
    verdict: str


def score_panel(
    personas: list[Persona],
    answers: dict[str, list[str | None]],
    messages: list[Message],
    outcome: Outcome,
    segments: list[str],
    level_order: dict[str, list[str]],
    *,
    n_boot: int,
    seed: int,
    min_cell: int = 30,
) -> tuple[SegmentCall, list[SegmentCall]]:
    if n_boot < 1:
        raise ValueError("n_boot must be positive")
    score_of = {option.key: option.score for option in outcome.options}
    columns = {message.id: _score_column(answers[message.id], score_of) for message in messages}
    positive_floor = outcome.positive_at_least
    rng = np.random.default_rng(seed)
    names = {message.id: message.name for message in messages}
    overall_index = np.arange(len(personas))
    overall = _call(
        segment="overall",
        level="all adults in the panel",
        indices=overall_index,
        columns=columns,
        names=names,
        positive_floor=positive_floor,
        rng=rng,
        n_boot=n_boot,
        min_cell=min_cell,
    )
    calls: list[SegmentCall] = []
    for segment in segments:
        seen = list(level_order.get(segment, []))
        extra = [
            persona.attributes[segment]
            for persona in personas
            if persona.attributes.get(segment) not in seen
        ]
        for level in seen + extra:
            indices = np.array(
                [
                    index
                    for index, persona in enumerate(personas)
                    if persona.attributes.get(segment) == level
                ],
                dtype=int,
            )
            if indices.size == 0:
                continue
            calls.append(
                _call(
                    segment=segment,
                    level=level,
                    indices=indices,
                    columns=columns,
                    names=names,
                    positive_floor=positive_floor,
                    rng=rng,
                    n_boot=n_boot,
                    min_cell=min_cell,
                )
            )
    return overall, calls


def _score_column(choices: list[str | None], score_of: dict[str, float]) -> FloatArray:
    column = np.empty(len(choices), dtype=np.float64)
    for index, choice in enumerate(choices):
        column[index] = np.nan if choice is None else score_of[choice]
    return column


def _call(
    *,
    segment: str,
    level: str,
    indices: NDArray[np.int_],
    columns: dict[str, FloatArray],
    names: dict[str, str],
    positive_floor: float | None,
    rng: np.random.Generator,
    n_boot: int,
    min_cell: int,
) -> SegmentCall:
    means = {message_id: _nanmean(column[indices]) for message_id, column in columns.items()}
    answered = _answered_count(columns, indices)
    positive = {
        message_id: _positive_share(column[indices], positive_floor)
        for message_id, column in columns.items()
    }
    ranked = sorted(means, key=lambda message_id: (-_sort_key(means[message_id]), message_id))
    if answered < min_cell or not np.isfinite(means[ranked[0]]):
        return SegmentCall(
            segment=segment,
            level=level,
            n=int(indices.size),
            n_answered=answered,
            means=means,
            positive_shares=positive,
            leader=None,
            runner_up=None,
            gap=None,
            gap_low=None,
            gap_high=None,
            verdict=f"Too few answers to call (n={answered})",
        )
    leader = ranked[0]
    runner = ranked[1]
    gap = means[leader] - means[runner]
    if not np.isfinite(gap):
        return SegmentCall(
            segment=segment,
            level=level,
            n=int(indices.size),
            n_answered=answered,
            means=means,
            positive_shares=positive,
            leader=None,
            runner_up=None,
            gap=None,
            gap_low=None,
            gap_high=None,
            verdict="Not enough scored answers to separate the messages",
        )
    gaps = np.empty(n_boot, dtype=np.float64)
    for replicate in range(n_boot):
        take = rng.choice(indices, size=int(indices.size), replace=True)
        gaps[replicate] = _nanmean(columns[leader][take]) - _nanmean(columns[runner][take])
    finite_gaps = gaps[np.isfinite(gaps)]
    low, high = (float(value) for value in np.quantile(finite_gaps, [0.025, 0.975]))
    if low <= 0 <= high:
        verdict = f"No clear winner ({names[leader]} leads, interval includes 0)"
    else:
        verdict = f"Leans {names[leader]}"
    return SegmentCall(
        segment=segment,
        level=level,
        n=int(indices.size),
        n_answered=answered,
        means=means,
        positive_shares=positive,
        leader=leader,
        runner_up=runner,
        gap=float(gap),
        gap_low=low,
        gap_high=high,
        verdict=verdict,
    )


def _nanmean(values: FloatArray) -> float:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return float("nan")
    return float(finite.mean())


def _answered_count(columns: dict[str, FloatArray], indices: NDArray[np.int_]) -> int:
    if not columns:
        return 0
    stacked = np.vstack([column[indices] for column in columns.values()])
    return int(np.any(np.isfinite(stacked), axis=0).sum())


def _positive_share(values: FloatArray, floor: float | None) -> float:
    finite = values[np.isfinite(values)]
    if finite.size == 0 or floor is None:
        return float("nan")
    return float(np.mean(finite >= floor))


def _sort_key(value: float) -> float:
    if not np.isfinite(value):
        return float("-inf")
    return value
