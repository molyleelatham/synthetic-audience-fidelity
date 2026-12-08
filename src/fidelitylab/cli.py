"""Command line for the fidelity lab and the client brief."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from fidelitylab.data.gss import build_ground_truth, ensure_dta
from fidelitylab.data.ons import sample_uk_panel
from fidelitylab.data.schema import GroundTruth
from fidelitylab.metrics.evaluate import evaluate_runs, to_markdown
from fidelitylab.models import Persona
from fidelitylab.paths import project_root
from fidelitylab.providers.base import Provider
from fidelitylab.providers.mock import MockProvider
from fidelitylab.providers.openai_compat import (
    OpenAICompatibleProvider,
    resolve_api_key,
    resolve_base_url,
    resolve_model,
)
from fidelitylab.report.brief import load_brief
from fidelitylab.report.render import render_html, render_markdown
from fidelitylab.report.score import score_panel
from fidelitylab.sampling.panel import achieved_margin_error, sample_personas
from fidelitylab.sampling.raking import rake
from fidelitylab.simulate.runner import SimConfig, simulate

GSS_TRUTH = "data/processed/gss2022_ground_truth.json"
GSS_RESULTS = "results/mock_gss2022"
BRIEF = "examples/briefs/uk_contents_insurance.yaml"
REPORT_DIR = "reports/uk_contents_insurance"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fidelitylab", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    prepare = sub.add_parser("prepare-gss", help="Download GSS 2022 and write weighted aggregates")
    prepare.add_argument("--zip", type=Path, default=None, help="Existing 2022_stata.zip")
    prepare.add_argument("--out", type=Path, default=None)
    prepare.set_defaults(func=_prepare)

    simulate_cmd = sub.add_parser(
        "simulate", help="Sample a GSS-matched panel and answer the benchmark"
    )
    _add_provider_args(simulate_cmd)
    simulate_cmd.add_argument("--n", type=int, default=400)
    simulate_cmd.add_argument("--seed", type=int, default=7)
    simulate_cmd.add_argument("--mode", choices=("persona", "default", "both"), default="both")
    simulate_cmd.add_argument(
        "--questions",
        default=None,
        help="Comma-separated GSS item ids. Default is the full 29-item benchmark.",
    )
    simulate_cmd.add_argument("--out-dir", type=Path, default=None)
    simulate_cmd.add_argument("--ground-truth", type=Path, default=None)
    simulate_cmd.set_defaults(func=_simulate)

    evaluate = sub.add_parser("evaluate", help="Score persona, default, and uniform against GSS")
    evaluate.add_argument("--persona", type=Path, default=None)
    evaluate.add_argument("--default", type=Path, default=None)
    evaluate.add_argument("--ground-truth", type=Path, default=None)
    evaluate.add_argument("--out-dir", type=Path, default=None)
    evaluate.add_argument("--n-boot", type=int, default=400)
    evaluate.add_argument("--seed", type=int, default=0)
    evaluate.set_defaults(func=_evaluate)

    report = sub.add_parser("report", help="Run a client brief and write markdown and HTML")
    report.add_argument("brief", type=Path, nargs="?", default=None)
    _add_provider_args(report)
    report.add_argument("--out-dir", type=Path, default=None)
    report.add_argument("--fidelity", type=Path, default=None)
    report.add_argument("--no-fidelity", action="store_true")
    report.add_argument("--n-boot", type=int, default=400)
    report.set_defaults(func=_report)

    demo = sub.add_parser("demo", help="Mock GSS benchmark plus the worked example brief")
    demo.add_argument("--n", type=int, default=400)
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--n-boot", type=int, default=400)
    demo.set_defaults(func=_demo)

    args = parser.parse_args(argv)
    return int(args.func(args))


def _add_provider_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--provider", choices=("mock", "openai"), default="mock")
    parser.add_argument("--dry-run", action="store_true", help="Force the mock provider")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--concurrency", type=int, default=8)


def _prepare(args: argparse.Namespace) -> int:
    root = project_root()
    dta = ensure_dta(root / "data" / "raw", zip_path=args.zip)
    truth = build_ground_truth(dta)
    out = args.out or (root / GSS_TRUTH)
    _write_model(out, truth.model_dump_json(indent=2))
    diagnostic = truth.raking_diagnostic
    print(f"wrote {out}")
    print(
        f"questions {len(truth.questions)}  complete cases {truth.metadata['n_complete_demographics']}"
    )
    print(
        f"IPF converged {diagnostic.four_way_converged} "
        f"max abs error {diagnostic.four_way_max_abs_error:.3e} "
        f"sex×age×region TV vs independence {diagnostic.sex_age_region_independence_tv:.4f}"
    )
    return 0


def _simulate(args: argparse.Namespace) -> int:
    root = project_root()
    truth = _load_truth(args.ground_truth or (root / GSS_TRUTH))
    out = args.out_dir or (root / GSS_RESULTS)
    out.mkdir(parents=True, exist_ok=True)
    provider = _provider(args)
    margins = truth.margins()
    fitted = rake(margins)
    if not fitted.converged:
        print("IPF did not converge on the GSS margins", file=sys.stderr)
        return 1
    personas = sample_personas(
        fitted.weights,
        margins,
        n=args.n,
        seed=args.seed,
        id_prefix=f"gss-s{args.seed}-",
    )
    sample_error = achieved_margin_error(personas, margins)
    questions = _select_questions(
        [item.as_question() for item in truth.questions], getattr(args, "questions", None)
    )
    metadata: dict[str, Any] = {
        "question_ids": [question.id for question in questions],
        "population": "gss2022",
        "negative_control": provider.name == "mock",
        "panel_fit": {
            "ipf_converged": fitted.converged,
            "ipf_iterations": fitted.iterations,
            "ipf_max_abs_error": fitted.max_abs_error,
            "sample_margin_error": sample_error,
            "sample_max_abs_error": max(sample_error.values()),
            "reference_independence_tv": truth.raking_diagnostic.sex_age_region_independence_tv,
        },
    }
    modes = ("persona", "default") if args.mode == "both" else (args.mode,)
    for mode in modes:
        panel = personas if mode == "persona" else _anonymous(args.n)
        config = SimConfig(
            seed=args.seed,
            temperature=args.temperature,
            concurrency=args.concurrency,
            max_retries=8,
            retry_base_delay_s=1.0,
            cache_path=out / "cache.sqlite",
        )
        run = asyncio.run(
            simulate(
                personas=panel,
                questions=questions,
                provider=provider,
                config=config,
                mode=mode,
                metadata=metadata if mode == "persona" else {**metadata, "panel_fit": None},
            )
        )
        path = out / f"simulation_{mode}.json"
        _write_model(path, run.model_dump_json(indent=2))
        print(
            f"wrote {path}  cache hits {run.metadata['cache_hits']} "
            f"misses {run.metadata['cache_misses']}"
        )
    return 0


def _evaluate(args: argparse.Namespace) -> int:
    root = project_root()
    out = args.out_dir or (root / GSS_RESULTS)
    truth = _load_truth(args.ground_truth or (root / GSS_TRUTH))
    persona = _load_run(args.persona or (out / "simulation_persona.json"))
    default = _load_run(args.default or (out / "simulation_default.json"))
    truth = _truth_for_run(truth, persona)
    report = evaluate_runs(truth, persona, default, n_boot=args.n_boot, seed=args.seed)
    _write_model(out / "evaluation.json", report.model_dump_json(indent=2))
    markdown = to_markdown(report)
    (out / "evaluation.md").write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


def _report(args: argparse.Namespace) -> int:
    root = project_root()
    brief_path = args.brief or (root / BRIEF)
    brief = load_brief(brief_path)
    if brief.audience.population != "uk_ons_2021_adults":
        print(f"unsupported population {brief.audience.population}", file=sys.stderr)
        return 1
    panel = sample_uk_panel(
        age_sex_region_csv=root / "data" / "ons" / "census2021-ts009-rgn.csv",
        tenure_csv=root / "data" / "ons" / "census2021-ts054-rgn.csv",
        n=brief.audience.n_personas,
        seed=brief.audience.seed,
    )
    out = args.out_dir or (root / REPORT_DIR)
    out.mkdir(parents=True, exist_ok=True)
    provider = _provider(args)
    config = SimConfig(
        seed=brief.audience.seed,
        temperature=args.temperature,
        concurrency=args.concurrency,
        max_retries=8,
        retry_base_delay_s=1.0,
        cache_path=out / "cache.sqlite",
    )
    run = asyncio.run(
        simulate(
            personas=panel.personas,
            questions=brief.questions(),
            provider=provider,
            config=config,
            mode="persona",
            metadata={"brief": str(brief_path), "audience": panel.diagnostics},
        )
    )
    level_order = {margin.name: list(margin.categories) for margin in panel.margins}
    overall, segments = score_panel(
        run.personas,
        run.answers,
        brief.messages,
        brief.outcome,
        brief.segments,
        level_order,
        n_boot=args.n_boot,
        seed=brief.audience.seed,
    )
    evaluation = None if args.no_fidelity else _maybe_evaluation(args.fidelity, root)
    markdown = render_markdown(
        brief,
        overall,
        segments,
        panel.diagnostics,
        evaluation,
        provider=provider.name,
        model=provider.model,
    )
    html = render_html(
        brief,
        overall,
        segments,
        panel.diagnostics,
        evaluation,
        provider=provider.name,
        model=provider.model,
    )
    (out / "report.md").write_text(markdown, encoding="utf-8")
    (out / "report.html").write_text(html, encoding="utf-8")
    print(f"wrote {out / 'report.md'}")
    print(f"wrote {out / 'report.html'}")
    print(overall.verdict)
    return 0


def _demo(args: argparse.Namespace) -> int:
    root = project_root()
    truth_path = root / GSS_TRUTH
    if not truth_path.is_file():
        code = _prepare(argparse.Namespace(zip=None, out=truth_path))
        if code != 0:
            return code
    out = root / GSS_RESULTS
    sim_args = argparse.Namespace(
        provider="mock",
        dry_run=True,
        temperature=0.7,
        concurrency=16,
        n=args.n,
        seed=args.seed,
        mode="both",
        out_dir=out,
        ground_truth=truth_path,
    )
    code = _simulate(sim_args)
    if code != 0:
        return code
    code = _evaluate(
        argparse.Namespace(
            persona=out / "simulation_persona.json",
            default=out / "simulation_default.json",
            ground_truth=truth_path,
            out_dir=out,
            n_boot=args.n_boot,
            seed=0,
        )
    )
    if code != 0:
        return code
    return _report(
        argparse.Namespace(
            brief=root / BRIEF,
            provider="mock",
            dry_run=True,
            temperature=0.7,
            concurrency=16,
            out_dir=root / REPORT_DIR,
            fidelity=out / "evaluation.json",
            no_fidelity=False,
            n_boot=args.n_boot,
        )
    )


def _provider(args: argparse.Namespace) -> Provider:
    if args.dry_run or args.provider == "mock":
        return MockProvider(temperature=args.temperature)
    key = resolve_api_key()
    if key is None:
        raise SystemExit(
            "No FIDELITY_API_KEY or OPENAI_API_KEY in the environment. "
            "Re-run with --dry-run to use the mock provider. No results were invented."
        )
    return OpenAICompatibleProvider(
        model=resolve_model(),
        api_key=key,
        base_url=resolve_base_url(),
        temperature=args.temperature,
    )


def _select_questions(questions: list[Any], spec: str | None) -> list[Any]:
    if not spec:
        return questions
    wanted = [part.strip() for part in spec.split(",") if part.strip()]
    by_id = {question.id: question for question in questions}
    missing = [item for item in wanted if item not in by_id]
    if missing:
        raise SystemExit(f"unknown question ids: {', '.join(missing)}")
    return [by_id[item] for item in wanted]


def _truth_for_run(truth: GroundTruth, run: Any) -> GroundTruth:
    """Score the items this run actually asked, in benchmark order."""
    present = set(run.answers)
    selected = [question for question in truth.questions if question.id in present]
    unknown = present - {question.id for question in truth.questions}
    if unknown:
        raise SystemExit(f"simulation has unknown question ids: {sorted(unknown)}")
    if not selected:
        raise SystemExit("simulation has no benchmark questions")
    return truth.model_copy(update={"questions": selected})


def _anonymous(n: int) -> list[Persona]:
    return [Persona(persona_id=f"default-{index:05d}", attributes={}) for index in range(n)]


def _load_truth(path: Path) -> GroundTruth:
    return GroundTruth.model_validate_json(path.read_text(encoding="utf-8"))


def _load_run(path: Path) -> Any:
    from fidelitylab.models import SimulationRun

    return SimulationRun.model_validate_json(path.read_text(encoding="utf-8"))


def _maybe_evaluation(path: Path | None, root: Path) -> Any:
    from fidelitylab.metrics.evaluate import EvaluationReport

    target = path or (root / GSS_RESULTS / "evaluation.json")
    if path is None and not target.is_file():
        return None
    if not target.is_file():
        raise SystemExit(f"fidelity file not found: {target}")
    return EvaluationReport.model_validate_json(target.read_text(encoding="utf-8"))


def _write_model(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8")
    # Touch json to make sure it parses. Cheap relative to the simulation.
    json.loads(payload)


if __name__ == "__main__":
    raise SystemExit(main())
