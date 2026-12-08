"""Demographic frames: raking and panel sampling."""

from fidelitylab.sampling.panel import (
    achieved_margin_error,
    sample_personas,
    total_variation,
)
from fidelitylab.sampling.raking import Margin, RakeError, RakeResult, rake

__all__ = [
    "Margin",
    "RakeError",
    "RakeResult",
    "achieved_margin_error",
    "rake",
    "sample_personas",
    "total_variation",
]
