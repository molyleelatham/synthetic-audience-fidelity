"""Provider protocol. Implementations must be deterministic given ``seed_key`` when they claim to be."""

from __future__ import annotations

from typing import Protocol

from fidelitylab.models import Completion, RenderedPrompt


class ProviderError(RuntimeError):
    """The provider failed in a way that will not improve on retry."""


class TransientProviderError(ProviderError):
    """Timeouts, rate limits, and 5xx responses."""


class Provider(Protocol):
    name: str
    model: str

    async def complete(self, prompt: RenderedPrompt, *, seed_key: str) -> Completion:
        """Return one answer. ``choice`` is an option key, or None when the reply cannot be parsed."""
