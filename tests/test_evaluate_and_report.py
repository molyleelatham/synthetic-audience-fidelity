from __future__ import annotations

from pathlib import Path

from fidelitylab.data.schema import (
    FactorSpec,
    GroundTruth,
    QuestionTruth,
    RakingDiagnostic,
    ReferenceJoint,
    ShareBlock,
)
from fidelitylab.metrics.evaluate import evaluate_runs
from fidelitylab.models import Option, Persona, Question, SimulationRun
from fidelitylab.report.brief import Brief, load_brief
from fidelitylab.report.score import score_panel

ROOT = Path(__file__).resolve().parents[1]


def _block(shares: list[float], n: int = 100) -> ShareBlock:
    weights = [share * n for share in shares]
    counts = [int(round(weight)) for weight in weights]
    # Keep the counts consistent with n without pretending they are the weights.
    counts[-1] = n - sum(counts[:-1])
    return ShareBlock(
        labels=["A", "B"],
        weighted_share=shares,
        unweighted_counts=counts,
        n_unweighted=n,
        weight_sum=float(n),
        kish_ess=float(n),
    )


def _truth() -> GroundTruth:
    young = _block([0.8, 0.2], n=40)
    mid = _block([0.5, 0.5], n=40)
    old = _block([0.2, 0.8], n=40)
    overall = _block([0.5, 0.5], n=120)
    question = QuestionTruth(
        id="q",
        text="Which?",
        topic="test",
        options=[Option(key="A", label="A"), Option(key="B", label="B")],
        overall=overall,
        by_factor={"age_band": {"young": young, "mid": mid, "old": old}},
    )
    return GroundTruth(
        metadata={"population": "fixture"},
        factors=[
            FactorSpec(
                name="age_band",
                categories=["young", "mid", "old"],
                weighted_share=[1 / 3, 1 / 3, 1 / 3],
                n_unweighted=120,
            )
        ],
        reference_joint=ReferenceJoint(
            factors=["age_band"],
            categories={"age_band": ["young", "mid", "old"]},
            weighted_mass=[1 / 3, 1 / 3, 1 / 3],
            shape=[3],
            n_unweighted=120,
        ),
        raking_diagnostic=RakingDiagnostic(
            four_way_converged=True,
            four_way_iterations=1,
            four_way_max_abs_error=0.0,
            sex_age_region_independence_tv=0.0,
            sex_age_region_n=120,
        ),
        questions=[question],
    )


def _personas() -> list[Persona]:
    personas: list[Persona] = []
    for level, letter, count in (("young", "A", 40), ("mid", "A", 20), ("old", "B", 40)):
        for index in range(count):
            personas.append(
                Persona(persona_id=f"{level}-{letter}-{index}", attributes={"age_band": level})
            )
    for index in range(20):
        personas.append(Persona(persona_id=f"mid-B-{index}", attributes={"age_band": "mid"}))
    return personas


def test_evaluate_separates_a_matching_panel_from_a_flat_one() -> None:
    truth = _truth()
    personas = _personas()
    # 40 young A, 20 mid A, 20 mid B, 40 old B. Overall 60/120 = 0.5 on A, matching the fixture.
    answers = ["A" if persona.persona_id.split("-")[1] == "A" else "B" for persona in personas]
    assert answers.count("A") == 60
    persona_run = SimulationRun(
        metadata={"provider": "fixture", "model": "fixture", "seed": 0},
        personas=personas,
        questions=[truth.questions[0].as_question()],
        answers={"q": answers},
    )
    default_personas = [Persona(persona_id=f"d{index}", attributes={}) for index in range(120)]
    default_run = SimulationRun(
        metadata={"provider": "fixture", "model": "fixture"},
        personas=default_personas,
        questions=[truth.questions[0].as_question()],
        answers={"q": ["A"] * 120},
    )
    report = evaluate_runs(truth, persona_run, default_run, n_boot=40, seed=1, min_cell=30)
    persona = report.method("persona")
    default = report.method("default")
    assert persona.questions[0].js == 0.0
    assert persona.questions[0].wasserstein == 0.0
    assert default.questions[0].js > 0.2
    assert report.lift_js_vs_default.point > 0
    detail = next(item for item in persona.steer_details if item.factor == "age_band")
    assert detail.correlation is not None
    assert detail.correlation > 0.95
    assert detail.sign_agreement == 1.0
    assert default.mean_steer_correlation is None
    assert default.mean_steer_sign_agreement is not None
    assert default.mean_steer_sign_agreement.point == 0.0


def test_score_panel_calls_a_clear_leader_and_withholds_a_tie() -> None:
    personas = [
        Persona(persona_id=f"p{index}", attributes={"sex": "female"}) for index in range(40)
    ]
    from fidelitylab.report.brief import Message, Outcome, OutcomeOption

    messages = [Message(id="a", name="Alpha", text="a"), Message(id="b", name="Beta", text="b")]
    outcome = Outcome(
        text="How likely?",
        positive_at_least=3,
        options=[
            OutcomeOption(key="A", label="High", score=4),
            OutcomeOption(key="B", label="Low", score=0),
        ],
    )
    clear_overall, _segments = score_panel(
        personas,
        {"a": ["A"] * 40, "b": ["B"] * 40},
        messages,
        outcome,
        ["sex"],
        {"sex": ["female"]},
        n_boot=50,
        seed=2,
    )
    assert clear_overall.leader == "a"
    assert clear_overall.verdict.startswith("Leans")
    assert clear_overall.gap_low is not None
    assert clear_overall.gap_low > 0
    tie_overall, _segments = score_panel(
        personas,
        {"a": ["A"] * 40, "b": ["A"] * 40},
        messages,
        outcome,
        ["sex"],
        {"sex": ["female"]},
        n_boot=30,
        seed=2,
    )
    assert "No clear winner" in tie_overall.verdict


def test_example_brief_loads() -> None:
    brief = load_brief(ROOT / "examples" / "briefs" / "uk_contents_insurance.yaml")
    assert isinstance(brief, Brief)
    assert len(brief.messages) == 3
    assert [option.key for option in brief.outcome.options] == ["A", "B", "C", "D", "E"]
    questions = brief.questions()
    assert questions[0].text.startswith("Contents cover")
    assert "how likely" in questions[0].text.lower()
    assert isinstance(questions[0], Question)


def test_small_cell_is_not_called() -> None:
    from fidelitylab.report.brief import Message, Outcome, OutcomeOption

    personas = [
        Persona(persona_id=f"p{index}", attributes={"region": "London"}) for index in range(10)
    ]
    overall, segments = score_panel(
        personas,
        {"a": ["A"] * 10, "b": ["B"] * 10},
        [Message(id="a", name="Alpha", text="a"), Message(id="b", name="Beta", text="b")],
        Outcome(
            text="?",
            options=[
                OutcomeOption(key="A", label="High", score=1),
                OutcomeOption(key="B", label="Low", score=0),
            ],
        ),
        ["region"],
        {"region": ["London"]},
        n_boot=10,
        seed=0,
        min_cell=30,
    )
    assert "Too few" in overall.verdict
    assert "Too few" in segments[0].verdict
