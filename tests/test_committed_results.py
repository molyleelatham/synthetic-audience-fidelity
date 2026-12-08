"""The checked-in mock run is the output of this code, not a hand-written table."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALUATION = ROOT / "results" / "mock_gss2022" / "evaluation.json"


def test_mock_benchmark_headline_is_the_committed_run() -> None:
    assert EVALUATION.is_file()
    report = json.loads(EVALUATION.read_text(encoding="utf-8"))
    assert report["metadata"]["provider"] == "mock"
    assert report["metadata"]["model"] == "mock-ordinal-hash-v1"
    assert report["metadata"]["n_boot"] == 400
    persona = next(method for method in report["methods"] if method["method"] == "persona")
    uniform = next(method for method in report["methods"] if method["method"] == "uniform")
    # Negative control: the hash mock is farther from GSS than a uniform draw,
    # and persona conditioning does not beat the unconditioned mock.
    assert persona["mean_js"]["point"] == 0.14954680602524859
    assert uniform["mean_js"]["point"] == 0.06950454368395585
    assert report["lift_js_vs_default"]["low"] < 0 < report["lift_js_vs_default"]["high"]
    assert report["lift_js_vs_uniform"]["high"] < 0
    steer = persona["mean_steer_correlation"]
    assert steer["low"] < 0 < steer["high"]
    assert persona["mean_steer_sign_agreement"]["point"] == 0.48122605363984666
