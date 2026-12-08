"""Markdown and self-contained HTML for a client message test."""

from __future__ import annotations

from html import escape
from typing import Any

from fidelitylab.metrics.evaluate import EvaluationReport
from fidelitylab.report.brief import Brief, Message
from fidelitylab.report.score import SegmentCall


def render_markdown(
    brief: Brief,
    overall: SegmentCall,
    segments: list[SegmentCall],
    fit: dict[str, Any],
    evaluation: EvaluationReport | None,
    *,
    provider: str,
    model: str,
) -> str:
    lines = [
        f"# {brief.client} — {brief.product}",
        "",
        brief.disclaimer,
        "",
        f"Provider `{provider}` / model `{model}`. Panel seed {brief.audience.seed}, "
        f"n={brief.audience.n_personas}. Audience: {brief.audience.name}.",
        "",
        "## How much to trust this",
        "",
        _fidelity_markdown(evaluation),
        "",
        "## Audience fit",
        "",
        _fit_markdown(fit),
        "",
        "## Overall",
        "",
        _call_markdown(overall, brief.messages),
        "",
        "## Segments",
        "",
    ]
    for call in segments:
        lines.append(f"### {call.segment}: {call.level}")
        lines.append("")
        lines.append(_call_markdown(call, brief.messages))
        lines.append("")
    lines.append(
        "A call is 'no clear winner' when the 95% persona-bootstrap interval on the "
        "full-sample leader's margin over second place includes zero. Cells under 30 "
        "answered personas are not called."
    )
    lines.append("")
    return "\n".join(lines)


def render_html(
    brief: Brief,
    overall: SegmentCall,
    segments: list[SegmentCall],
    fit: dict[str, Any],
    evaluation: EvaluationReport | None,
    *,
    provider: str,
    model: str,
) -> str:
    max_score = max(option.score for option in brief.outcome.options)
    body = [
        "<header>",
        f"<p class='kicker'>{escape(brief.product)}</p>",
        f"<h1>{escape(brief.client)}</h1>",
        f"<p class='disclaimer'>{escape(brief.disclaimer)}</p>",
        "<p class='meta'>"
        f"Provider {escape(provider)} · model {escape(model)} · "
        f"seed {brief.audience.seed} · n={brief.audience.n_personas} · "
        f"{escape(brief.audience.name)}</p>",
        "</header>",
        "<section class='caveat'>",
        "<h2>How much to trust this</h2>",
        _fidelity_html(evaluation),
        "</section>",
        "<section>",
        "<h2>Audience fit</h2>",
        _fit_html(fit),
        "</section>",
        "<section>",
        "<h2>Overall</h2>",
        _call_html(overall, brief.messages, max_score),
        "</section>",
        "<section>",
        "<h2>Segments</h2>",
    ]
    current = ""
    for call in segments:
        if call.segment != current:
            if current:
                body.append("</div>")
            current = call.segment
            body.append(f"<div class='group'><h3>{escape(call.segment.replace('_', ' '))}</h3>")
        body.append(_call_html(call, brief.messages, max_score))
    if current:
        body.append("</div>")
    body.append("</section>")
    body.append(
        "<footer>A call is “no clear winner” when the 95% persona-bootstrap interval "
        "on the leader’s margin over second place includes zero. Cells under 30 "
        "answered personas are not called. Scores use the brief’s outcome scale.</footer>"
    )
    return _DOCUMENT.format(body="\n".join(body), title=escape(f"{brief.client} — {brief.product}"))


def _fidelity_markdown(evaluation: EvaluationReport | None) -> str:
    if evaluation is None:
        return (
            "No benchmark evaluation was attached. This report does not say how close "
            "the panel is to any real population."
        )
    persona = evaluation.method("persona")
    provider = evaluation.metadata.get("provider")
    if provider == "mock":
        lead = (
            "The numbers below are from the mock provider on the GSS 2022 benchmark. "
            "They check that the pipeline runs. They are not an estimate of how close "
            "a language model is to real respondents, and they are not a UK result."
        )
    else:
        lead = (
            f"Fidelity is from `{evaluation.metadata.get('model')}` on the GSS 2022 "
            "benchmark (US adults, post-stratified weight WTSSNRPS_AS). The client "
            "audience is England and Wales. A US gap does not transfer to this brief; "
            "use it as a ceiling on trust, not as a UK validation."
        )
    return (
        f"{lead}\n\n"
        f"- Persona mean JS {persona.mean_js.point:.4f} "
        f"({persona.mean_js.low:.4f} – {persona.mean_js.high:.4f}); "
        f"mean Wasserstein-1 {persona.mean_wasserstein.point:.4f} "
        f"({persona.mean_wasserstein.low:.4f} – {persona.mean_wasserstein.high:.4f}).\n"
        f"- JS lift vs unconditioned model: {evaluation.lift_js_vs_default.point:.4f} "
        f"({evaluation.lift_js_vs_default.low:.4f} – {evaluation.lift_js_vs_default.high:.4f}). "
        "Positive means the persona panel is closer to GSS than the unconditioned model.\n"
        f"- JS lift vs uniform: {evaluation.lift_js_vs_uniform.point:.4f} "
        f"({evaluation.lift_js_vs_uniform.low:.4f} – {evaluation.lift_js_vs_uniform.high:.4f})."
    )


def _fidelity_html(evaluation: EvaluationReport | None) -> str:
    return _html_blocks(_fidelity_markdown(evaluation))


def _fit_markdown(fit: dict[str, Any]) -> str:
    errors = fit.get("sample_margin_error", {})
    error_text = ", ".join(f"{name} {value:.3f}" for name, value in errors.items())
    return (
        f"{fit.get('panel', '')}\n\n"
        f"- Census adults 18+ in the sex × age × region table: {fit.get('n_adults'):,}. "
        f"Households in the tenure table: {fit.get('n_households'):,}.\n"
        f"- Total variation between the published sex × age × region joint and the "
        f"independence joint (what uniform-seed raking would have produced): "
        f"{fit.get('independence_tv'):.4f}.\n"
        f"- Uniform-seed IPF max absolute marginal error: {fit.get('ipf_from_uniform_max_abs_error'):.2e} "
        f"(converged: {fit.get('ipf_from_uniform_converged')}).\n"
        f"- This finite panel's max absolute marginal error: {fit.get('sample_max_abs_error'):.3f} "
        f"({error_text}).\n"
        f"- {fit.get('tenure_note', '')}\n"
        "- Census tables: ONS TS009 and TS054 via Nomis, under the Open Government Licence v3.0."
    )


def _fit_html(fit: dict[str, Any]) -> str:
    return _html_blocks(_fit_markdown(fit))


def _html_blocks(text: str) -> str:
    blocks: list[str] = []
    for chunk in text.split("\n\n"):
        lines = [line for line in chunk.split("\n") if line]
        if lines and all(line.startswith("- ") for line in lines):
            items = "".join(f"<li>{escape(line[2:])}</li>" for line in lines)
            blocks.append(f"<ul>{items}</ul>")
            continue
        blocks.append("<p>" + "<br>".join(escape(line) for line in lines) + "</p>")
    return "".join(blocks)


def _call_markdown(call: SegmentCall, messages: list[Message]) -> str:
    header = f"{call.verdict}. Answered {call.n_answered} of {call.n}."
    if call.gap is not None and call.leader and call.runner_up:
        names = {message.id: message.name for message in messages}
        header += (
            f" Gap {names[call.leader]} minus {names[call.runner_up]}: {call.gap:.3f} "
            f"({call.gap_low:.3f} – {call.gap_high:.3f})."
        )
    rows = [
        "| Message | Mean score | Share at or above the positive cut |",
        "| --- | ---: | ---: |",
    ]
    names = {message.id: message.name for message in messages}
    for message in messages:
        mean = call.means[message.id]
        share = call.positive_shares[message.id]
        share_text = "—" if share != share else f"{share:.1%}"
        mean_text = "—" if mean != mean else f"{mean:.3f}"
        rows.append(f"| {names[message.id]} | {mean_text} | {share_text} |")
    return header + "\n\n" + "\n".join(rows)


def _call_html(call: SegmentCall, messages: list[Message], max_score: float) -> str:
    names = {message.id: message.name for message in messages}
    title = f"{escape(call.level)}" if call.segment != "overall" else "All adults in the panel"
    bits = [f"<article><h4>{title}</h4>", f"<p class='verdict'>{escape(call.verdict)}</p>"]
    bits.append(f"<p class='meta'>Answered {call.n_answered} of {call.n}.</p>")
    if call.gap is not None and call.leader and call.runner_up and call.gap_low is not None:
        bits.append(
            "<p class='meta'>Gap "
            f"{escape(names[call.leader])} minus {escape(names[call.runner_up])}: "
            f"{call.gap:.3f} ({call.gap_low:.3f} – {call.gap_high:.3f}).</p>"
        )
    bits.append(
        "<table><thead><tr><th>Message</th><th>Mean</th><th></th><th>Positive</th></tr></thead><tbody>"
    )
    for message in messages:
        mean = call.means[message.id]
        share = call.positive_shares[message.id]
        width = (
            0.0
            if max_score <= 0 or mean != mean
            else max(0.0, min(100.0, 100.0 * mean / max_score))
        )
        share_text = "—" if share != share else f"{share:.1%}"
        mean_text = "—" if mean != mean else f"{mean:.2f}"
        bits.append(
            "<tr>"
            f"<td>{escape(names[message.id])}</td>"
            f"<td class='num'>{mean_text}</td>"
            f"<td><span class='bar' style='width:{width:.1f}%'></span></td>"
            f"<td class='num'>{share_text}</td>"
            "</tr>"
        )
    bits.append("</tbody></table></article>")
    return "\n".join(bits)


_DOCUMENT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ color-scheme: light; }}
body {{
  margin: 0 auto;
  max-width: 820px;
  padding: 48px 24px 80px;
  background: #f3efe6;
  color: #1c1915;
  font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
  line-height: 1.45;
}}
h1 {{ font-weight: 500; font-size: 2.4rem; letter-spacing: -0.03em; margin: 0.1em 0 0.2em; }}
h2 {{ font-size: 1.25rem; font-weight: 600; margin: 2rem 0 0.6rem; }}
h3 {{ font-size: 1rem; letter-spacing: 0.04em; text-transform: uppercase; color: #5c5346; }}
h4 {{ margin: 0.2rem 0; font-size: 1.05rem; }}
.kicker {{ letter-spacing: 0.14em; text-transform: uppercase; font-size: 0.75rem; color: #6b6256; margin: 0; }}
.disclaimer {{ font-size: 1.05rem; }}
.meta {{ color: #5c5346; font-size: 0.92rem; }}
.caveat {{
  background: #3c2a22;
  color: #f6efe4;
  padding: 18px 20px;
  border-radius: 6px;
}}
.caveat h2 {{ color: #f6efe4; margin-top: 0; }}
article {{
  background: #faf7f1;
  border: 1px solid #e2d9cb;
  border-radius: 6px;
  padding: 12px 14px;
  margin: 10px 0;
}}
.verdict {{ font-weight: 600; margin: 0.2rem 0; }}
ul {{ margin: 0.3rem 0 0.6rem; padding-left: 1.2rem; }}
.caveat ul {{ color: #f6efe4; }}
table {{ width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }}
th, td {{ text-align: left; padding: 4px 6px; vertical-align: middle; }}
td.num, th:nth-child(2), th:nth-child(4) {{ text-align: right; }}
.bar {{
  display: block;
  height: 8px;
  background: #1f4b3a;
  border-radius: 99px;
}}
footer {{ margin-top: 2.5rem; color: #5c5346; font-size: 0.9rem; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""
