"""Compare a persona panel, an unconditioned model, and a uniform draw to GSS.

The human distribution is the weighted share. The synthetic distribution is the
empirical frequency of sampled answers, which is what a persona panel actually
returns. The uniform baseline is the exact 1/K distribution, not a finite
sample: it is a reference, and a finite panel is not given a sampling-error
discount against it.

Bootstrap replicates resample benchmark questions, resample personas, and draw
a multinomial of the unweighted human sample size from the weighted share.
They do not redraw GSS clusters, so the intervals understate design variance.
"""

from __future__ import annotations

from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field

from fidelitylab.data.schema import GroundTruth, QuestionTruth
from fidelitylab.metrics.distances import js_divergence, wasserstein_ordinal
from fidelitylab.metrics.steerability import SteerResult, compare_subgroup_means, ordinal_mean
from fidelitylab.models import SimulationRun

MIN_CELL = 30
SyntheticKind = Literal["empirical", "exact"]


class Interval(BaseModel):
    model_config = ConfigDict(frozen=True)

    point: float
    low: float
    high: float


class QuestionScore(BaseModel):
    model_config = ConfigDict(frozen=True)

    question_id: str
    topic: str
    js: float
    wasserstein: float
    n_real: int
    n_synth: int
    n_refusal: int
    synthetic: SyntheticKind


class SteerDetail(BaseModel):
    model_config = ConfigDict(frozen=True)

    question_id: str
    factor: str
    correlation: float | None
    sign_agreement: float | None
    n_groups: int
    note: str | None = None


class MethodScore(BaseModel):
    model_config = ConfigDict(frozen=True)

    method: str
    mean_js: Interval
    mean_wasserstein: Interval
    mean_steer_correlation: Interval | None
    mean_steer_sign_agreement: Interval | None
    questions: list[QuestionScore]
    steer_details: list[SteerDetail]


class EvaluationReport(BaseModel):
    metadata: dict[str, Any] = Field(default_factory=dict)
    methods: list[MethodScore]
    lift_js_vs_default: Interval
    lift_wasserstein_vs_default: Interval
    lift_js_vs_uniform: Interval
    lift_wasserstein_vs_uniform: Interval

    def method(self, name: str) -> MethodScore:
        for item in self.methods:
            if item.method == name:
                return item
        raise KeyError(name)


def evaluate_runs(
    truth: GroundTruth,
    persona_run: SimulationRun,
    default_run: SimulationRun,
    *,
    n_boot: int = 400,
    seed: int = 0,
    min_cell: int = MIN_CELL,
) -> EvaluationReport:
    if n_boot < 1:
        raise ValueError("n_boot must be positive")
    questions = truth.questions
    persona_ranks = _aligned_ranks(questions, persona_run)
    default_ranks = _aligned_ranks(questions, default_run)
    factors = [factor.name for factor in truth.factors]
    attributes = {
        factor: np.array(
            [persona.attributes[factor] for persona in persona_run.personas], dtype=object
        )
        for factor in factors
    }
    point = _point(
        questions,
        persona_ranks,
        default_ranks,
        attributes,
        factors,
        min_cell,
        n_persona=len(persona_run.personas),
    )
    rng = np.random.default_rng(seed)
    boots = _bootstrap(
        questions,
        persona_ranks,
        default_ranks,
        attributes,
        factors,
        min_cell,
        rng,
        n_boot,
    )
    methods = [
        _method("persona", point, boots, "persona"),
        _method("default", point, boots, "default"),
        _method("uniform", point, boots, "uniform"),
    ]
    return EvaluationReport(
        metadata={
            "n_boot": n_boot,
            "bootstrap_seed": seed,
            "min_cell": min_cell,
            "provider": persona_run.metadata.get("provider"),
            "model": persona_run.metadata.get("model"),
            "temperature": persona_run.metadata.get("temperature"),
            "prompt_version": persona_run.metadata.get("prompt_version"),
            "panel_seed": persona_run.metadata.get("seed"),
            "panel_fit": persona_run.metadata.get("panel_fit"),
            "population": "GSS 2022, weight wtssnrps_as",
            "variance_note": (
                "Percentile intervals resample benchmark questions and personas, and draw "
                "a multinomial of the unweighted respondent count from the weighted human "
                "share. They are not GSS design-based intervals: vstrat and vpsu are ignored, "
                "so the intervals are too narrow as a statement of survey variance."
            ),
        },
        methods=methods,
        lift_js_vs_default=_lift(point, boots, "js", "default"),
        lift_wasserstein_vs_default=_lift(point, boots, "wasserstein", "default"),
        lift_js_vs_uniform=_lift(point, boots, "js", "uniform"),
        lift_wasserstein_vs_uniform=_lift(point, boots, "wasserstein", "uniform"),
    )


def to_markdown(report: EvaluationReport) -> str:
    persona = report.method("persona")
    default = report.method("default")
    uniform = report.method("uniform")
    lines = [
        "# GSS 2022 fidelity",
        "",
        f"Provider `{report.metadata.get('provider')}` / model `{report.metadata.get('model')}`. "
        f"Bootstrap {report.metadata.get('n_boot')} replicates, seed {report.metadata.get('bootstrap_seed')}.",
        "",
        "Lift is distance(baseline) − distance(persona). Positive means the persona panel is closer to the weighted GSS distribution.",
        "",
        "| | Mean JS (base 2) | 95% interval | Mean Wasserstein-1 | 95% interval |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for method in (persona, default, uniform):
        lines.append(
            f"| {method.method} | {method.mean_js.point:.4f} | "
            f"{method.mean_js.low:.4f} – {method.mean_js.high:.4f} | "
            f"{method.mean_wasserstein.point:.4f} | "
            f"{method.mean_wasserstein.low:.4f} – {method.mean_wasserstein.high:.4f} |"
        )
    lines.extend(
        [
            "",
            f"- JS lift vs default: {report.lift_js_vs_default.point:.4f} "
            f"({report.lift_js_vs_default.low:.4f} – {report.lift_js_vs_default.high:.4f})",
            f"- JS lift vs uniform: {report.lift_js_vs_uniform.point:.4f} "
            f"({report.lift_js_vs_uniform.low:.4f} – {report.lift_js_vs_uniform.high:.4f})",
            f"- Wasserstein lift vs default: {report.lift_wasserstein_vs_default.point:.4f} "
            f"({report.lift_wasserstein_vs_default.low:.4f} – {report.lift_wasserstein_vs_default.high:.4f})",
            f"- Wasserstein lift vs uniform: {report.lift_wasserstein_vs_uniform.point:.4f} "
            f"({report.lift_wasserstein_vs_uniform.low:.4f} – {report.lift_wasserstein_vs_uniform.high:.4f})",
            "",
            _steer_line("Persona", persona),
            _steer_line("Default model", default),
            _steer_line("Uniform", uniform),
            "",
            report.metadata.get("variance_note", ""),
            "",
            "## Per question (persona panel)",
            "",
            "| Question | Topic | JS | Wasserstein | Human n | Synthetic n | Refusals |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    ordered = sorted(persona.questions, key=lambda item: item.js, reverse=True)
    for item in ordered:
        lines.append(
            f"| {item.question_id} | {item.topic} | {item.js:.4f} | {item.wasserstein:.4f} | "
            f"{item.n_real} | {item.n_synth} | {item.n_refusal} |"
        )
    lines.append("")
    return "\n".join(lines)


class _Points(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    js: dict[str, float]
    wasserstein: dict[str, float]
    questions: dict[str, list[QuestionScore]]
    steer: dict[str, list[SteerDetail]]


def _point(
    questions: list[QuestionTruth],
    persona_ranks: list[NDArray[np.int16]],
    default_ranks: list[NDArray[np.int16]],
    attributes: dict[str, NDArray[np.object_]],
    factors: list[str],
    min_cell: int,
    *,
    n_persona: int,
) -> _Points:
    js: dict[str, list[float]] = {"persona": [], "default": [], "uniform": []}
    wass: dict[str, list[float]] = {"persona": [], "default": [], "uniform": []}
    scores: dict[str, list[QuestionScore]] = {"persona": [], "default": [], "uniform": []}
    steer: dict[str, list[SteerDetail]] = {"persona": [], "default": [], "uniform": []}
    for index, question in enumerate(questions):
        real = np.asarray(question.overall.weighted_share, dtype=np.float64)
        k = real.size
        persona = _empirical(persona_ranks[index], k)
        default = _empirical(default_ranks[index], k)
        uniform = np.ones(k, dtype=np.float64)
        if persona is None or default is None:
            raise ValueError(f"{question.id} produced no parsed answers")
        packs: dict[str, tuple[NDArray[np.float64], int, int, SyntheticKind]] = {
            "persona": (
                persona,
                _count_valid(persona_ranks[index]),
                _count_refusal(persona_ranks[index]),
                "empirical",
            ),
            "default": (
                default,
                _count_valid(default_ranks[index]),
                _count_refusal(default_ranks[index]),
                "empirical",
            ),
            "uniform": (uniform, n_persona, 0, "exact"),
        }
        for method, (synth, n_synth, n_refusal, kind) in packs.items():
            js_value = js_divergence(real, synth)
            w_value = wasserstein_ordinal(real, synth)
            js[method].append(js_value)
            wass[method].append(w_value)
            scores[method].append(
                QuestionScore(
                    question_id=question.id,
                    topic=question.topic,
                    js=js_value,
                    wasserstein=w_value,
                    n_real=question.overall.n_unweighted,
                    n_synth=n_synth,
                    n_refusal=n_refusal,
                    synthetic=kind,
                )
            )
        steer["persona"].extend(
            _persona_steer(question, persona_ranks[index], attributes, factors, min_cell)
        )
        steer["default"].extend(
            _constant_steer(question, float(ordinal_mean(default)), factors, min_cell)
        )
        steer["uniform"].extend(_constant_steer(question, (k - 1) / 2, factors, min_cell))
    return _Points(
        js={name: float(np.mean(values)) for name, values in js.items()},
        wasserstein={name: float(np.mean(values)) for name, values in wass.items()},
        questions=scores,
        steer=steer,
    )


def _bootstrap(
    questions: list[QuestionTruth],
    persona_ranks: list[NDArray[np.int16]],
    default_ranks: list[NDArray[np.int16]],
    attributes: dict[str, NDArray[np.object_]],
    factors: list[str],
    min_cell: int,
    rng: np.random.Generator,
    n_boot: int,
) -> dict[str, NDArray[np.float64]]:
    n_q = len(questions)
    n_p = int(persona_ranks[0].shape[0]) if persona_ranks else 0
    n_d = int(default_ranks[0].shape[0]) if default_ranks else 0
    keys = (
        "js_persona",
        "js_default",
        "js_uniform",
        "w_persona",
        "w_default",
        "w_uniform",
        "steer_corr",
        "steer_sign",
        "lift_js_default",
        "lift_js_uniform",
        "lift_w_default",
        "lift_w_uniform",
    )
    store = {key: np.empty(n_boot, dtype=np.float64) for key in keys}
    for replicate in range(n_boot):
        drawn_q = rng.integers(0, n_q, size=n_q)
        drawn_p = rng.integers(0, n_p, size=n_p)
        drawn_d = rng.integers(0, n_d, size=n_d)
        js_p: list[float] = []
        js_d: list[float] = []
        js_u: list[float] = []
        w_p: list[float] = []
        w_d: list[float] = []
        w_u: list[float] = []
        corrs: list[float] = []
        signs: list[float] = []
        attr_b = {factor: values[drawn_p] for factor, values in attributes.items()}
        for question_index in drawn_q:
            question = questions[int(question_index)]
            probs = np.asarray(question.overall.weighted_share, dtype=np.float64)
            probs = probs / float(probs.sum())
            real = rng.multinomial(question.overall.n_unweighted, probs).astype(np.float64)
            k = probs.size
            persona = _empirical(persona_ranks[int(question_index)][drawn_p], k)
            default = _empirical(default_ranks[int(question_index)][drawn_d], k)
            uniform = np.ones(k, dtype=np.float64)
            if persona is None or default is None:
                continue
            js_p.append(js_divergence(real, persona))
            js_d.append(js_divergence(real, default))
            js_u.append(js_divergence(real, uniform))
            w_p.append(wasserstein_ordinal(real, persona))
            w_d.append(wasserstein_ordinal(real, default))
            w_u.append(wasserstein_ordinal(real, uniform))
            details = _persona_steer(
                question,
                persona_ranks[int(question_index)][drawn_p],
                attr_b,
                factors,
                min_cell,
                real_override=_resampled_real_means(question, factors, min_cell, rng),
                eligible_override=_eligible_levels(
                    question, persona_ranks[int(question_index)], attributes, factors, min_cell
                ),
            )
            for detail in details:
                if detail.correlation is not None:
                    corrs.append(detail.correlation)
                if detail.sign_agreement is not None:
                    signs.append(detail.sign_agreement)
        if not js_p:
            raise RuntimeError("bootstrap replicate had no scored questions")
        store["js_persona"][replicate] = float(np.mean(js_p))
        store["js_default"][replicate] = float(np.mean(js_d))
        store["js_uniform"][replicate] = float(np.mean(js_u))
        store["w_persona"][replicate] = float(np.mean(w_p))
        store["w_default"][replicate] = float(np.mean(w_d))
        store["w_uniform"][replicate] = float(np.mean(w_u))
        store["steer_corr"][replicate] = float(np.mean(corrs)) if corrs else np.nan
        store["steer_sign"][replicate] = float(np.mean(signs)) if signs else np.nan
        store["lift_js_default"][replicate] = (
            store["js_default"][replicate] - store["js_persona"][replicate]
        )
        store["lift_js_uniform"][replicate] = (
            store["js_uniform"][replicate] - store["js_persona"][replicate]
        )
        store["lift_w_default"][replicate] = (
            store["w_default"][replicate] - store["w_persona"][replicate]
        )
        store["lift_w_uniform"][replicate] = (
            store["w_uniform"][replicate] - store["w_persona"][replicate]
        )
    return store


def _method(
    name: str, point: _Points, boots: dict[str, NDArray[np.float64]], prefix: str
) -> MethodScore:
    steer = point.steer[name]
    return MethodScore(
        method=name,
        mean_js=_interval(point.js[name], boots[f"js_{prefix}"]),
        mean_wasserstein=_interval(point.wasserstein[name], boots[f"w_{prefix}"]),
        mean_steer_correlation=_steer_interval(steer, boots, "correlation")
        if name == "persona"
        else _flat_steer(steer, "correlation"),
        mean_steer_sign_agreement=_steer_interval(steer, boots, "sign")
        if name == "persona"
        else _flat_steer(steer, "sign"),
        questions=point.questions[name],
        steer_details=steer,
    )


def _lift(
    point: _Points, boots: dict[str, NDArray[np.float64]], metric: str, baseline: str
) -> Interval:
    key = "js" if metric == "js" else "wasserstein"
    point_value = (
        point.js[baseline] - point.js["persona"]
        if metric == "js"
        else (point.wasserstein[baseline] - point.wasserstein["persona"])
    )
    boot_key = f"lift_{'js' if metric == 'js' else 'w'}_{baseline}"
    del key
    return _interval(point_value, boots[boot_key])


def _interval(point: float, samples: NDArray[np.float64]) -> Interval:
    finite = samples[np.isfinite(samples)]
    if finite.size == 0:
        return Interval(point=point, low=point, high=point)
    low, high = np.quantile(finite, [0.025, 0.975])
    return Interval(point=point, low=float(low), high=float(high))


def _steer_interval(
    details: list[SteerDetail], boots: dict[str, NDArray[np.float64]], kind: str
) -> Interval | None:
    if kind == "correlation":
        values = [detail.correlation for detail in details if detail.correlation is not None]
        samples = boots["steer_corr"]
    else:
        values = [detail.sign_agreement for detail in details if detail.sign_agreement is not None]
        samples = boots["steer_sign"]
    if not values:
        return None
    return _interval(float(np.mean(values)), samples)


def _flat_steer(details: list[SteerDetail], kind: str) -> Interval | None:
    if kind == "correlation":
        return None
    values = [detail.sign_agreement for detail in details if detail.sign_agreement is not None]
    if not values:
        return None
    point = float(np.mean(values))
    return Interval(point=point, low=point, high=point)


def _aligned_ranks(questions: list[QuestionTruth], run: SimulationRun) -> list[NDArray[np.int16]]:
    ranks: list[NDArray[np.int16]] = []
    for question in questions:
        if question.id not in run.answers:
            raise ValueError(f"simulation is missing {question.id}")
        choices = run.answers[question.id]
        if len(choices) != len(run.personas):
            raise ValueError(f"{question.id} answers do not align with personas")
        lookup = {option.key: index for index, option in enumerate(question.options)}
        column = np.empty(len(choices), dtype=np.int16)
        for index, choice in enumerate(choices):
            column[index] = -1 if choice is None else lookup[choice]
        ranks.append(column)
    return ranks


def _empirical(ranks: NDArray[np.int16], k: int) -> NDArray[np.float64] | None:
    valid = ranks[ranks >= 0]
    if valid.size == 0:
        return None
    return np.bincount(valid, minlength=k).astype(np.float64)


def _count_valid(ranks: NDArray[np.int16]) -> int:
    return int(np.sum(ranks >= 0))


def _count_refusal(ranks: NDArray[np.int16]) -> int:
    return int(np.sum(ranks < 0))


def _eligible_levels(
    question: QuestionTruth,
    ranks: NDArray[np.int16],
    attributes: dict[str, NDArray[np.object_]],
    factors: list[str],
    min_cell: int,
) -> dict[str, list[str]]:
    eligible: dict[str, list[str]] = {}
    for factor in factors:
        levels: list[str] = []
        for level, block in question.by_factor.get(factor, {}).items():
            if block.n_unweighted < min_cell:
                continue
            chosen = ranks[attributes[factor] == level]
            chosen = chosen[chosen >= 0]
            if int(chosen.size) < min_cell:
                continue
            levels.append(level)
        eligible[factor] = levels
    return eligible


def _persona_steer(
    question: QuestionTruth,
    ranks: NDArray[np.int16],
    attributes: dict[str, NDArray[np.object_]],
    factors: list[str],
    min_cell: int,
    *,
    real_override: dict[str, dict[str, float]] | None = None,
    eligible_override: dict[str, list[str]] | None = None,
) -> list[SteerDetail]:
    eligible = eligible_override or _eligible_levels(question, ranks, attributes, factors, min_cell)
    details: list[SteerDetail] = []
    for factor in factors:
        if real_override is None:
            real = {
                level: ordinal_mean(np.asarray(block.weighted_share, dtype=np.float64))
                for level, block in question.by_factor.get(factor, {}).items()
                if level in eligible[factor]
            }
        else:
            real = {
                level: real_override[factor][level]
                for level in eligible[factor]
                if level in real_override[factor]
            }
        synthetic = _group_means(ranks, attributes[factor], eligible[factor])
        result = compare_subgroup_means(real, synthetic)
        details.append(_detail(question.id, factor, result))
    return details


def _constant_steer(
    question: QuestionTruth,
    constant: float,
    factors: list[str],
    min_cell: int,
) -> list[SteerDetail]:
    details: list[SteerDetail] = []
    for factor in factors:
        real = {
            level: ordinal_mean(np.asarray(block.weighted_share, dtype=np.float64))
            for level, block in question.by_factor.get(factor, {}).items()
            if block.n_unweighted >= min_cell
        }
        synthetic = {level: constant for level in real}
        result = compare_subgroup_means(real, synthetic)
        details.append(_detail(question.id, factor, result))
    return details


def _resampled_real_means(
    question: QuestionTruth,
    factors: list[str],
    min_cell: int,
    rng: np.random.Generator,
) -> dict[str, dict[str, float]]:
    means: dict[str, dict[str, float]] = {}
    for factor in factors:
        factor_means: dict[str, float] = {}
        for level, block in question.by_factor.get(factor, {}).items():
            if block.n_unweighted < min_cell:
                continue
            probs = np.asarray(block.weighted_share, dtype=np.float64)
            probs = probs / float(probs.sum())
            drawn = rng.multinomial(block.n_unweighted, probs).astype(np.float64)
            factor_means[level] = ordinal_mean(drawn)
        means[factor] = factor_means
    return means


def _group_means(
    ranks: NDArray[np.int16], attributes: NDArray[np.object_], levels: list[str]
) -> dict[str, float]:
    means: dict[str, float] = {}
    for level in levels:
        chosen = ranks[attributes == level]
        chosen = chosen[chosen >= 0]
        if chosen.size == 0:
            continue
        means[level] = float(chosen.mean())
    return means


def _detail(question_id: str, factor: str, result: SteerResult) -> SteerDetail:
    return SteerDetail(
        question_id=question_id,
        factor=factor,
        correlation=result.correlation,
        sign_agreement=result.sign_agreement,
        n_groups=result.n_groups,
        note=result.note,
    )


def _fmt_interval(interval: Interval | None) -> str:
    if interval is None:
        return "undefined"
    if interval.low == interval.high:
        return f"{interval.point:.3f}"
    return f"{interval.point:.3f} ({interval.low:.3f} – {interval.high:.3f})"


def _steer_line(label: str, method: MethodScore) -> str:
    return (
        f"- {label} steerability: correlation {_fmt_interval(method.mean_steer_correlation)}; "
        f"pairwise sign agreement {_fmt_interval(method.mean_steer_sign_agreement)}."
    )
