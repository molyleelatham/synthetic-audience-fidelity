"""The OpenRouter run is the committed artifact, not a hand-edited table."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALUATION = ROOT / "results" / "gemini25_flash_lite_gss2022" / "evaluation.json"
REPORT = ROOT / "reports" / "uk_contents_insurance_gemini" / "report.md"


def test_gemini_flash_lite_headline() -> None:
    report = json.loads(EVALUATION.read_text(encoding="utf-8"))
    assert report["metadata"]["model"] == "google/gemini-2.5-flash-lite"
    assert report["metadata"]["temperature"] == 0.0
    assert report["metadata"]["n_boot"] == 400
    persona = next(method for method in report["methods"] if method["method"] == "persona")
    assert len(persona["questions"]) == 20
    assert persona["mean_js"]["point"] == 0.1711974521329951
    assert report["lift_js_vs_default"]["low"] > 0
    assert report["lift_js_vs_uniform"]["high"] < 0
    steer = persona["mean_steer_correlation"]
    assert steer["low"] > 0
    assert all(item["n_refusal"] == 0 for item in persona["questions"])


def test_live_brief_names_the_model_and_the_call() -> None:
    text = REPORT.read_text(encoding="utf-8")
    assert "google/gemini-2.5-flash-lite" in text
    assert "Leans Someone picks up" in text
    assert "0.323" in text
    assert "not a UK validation" in text
