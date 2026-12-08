"""A deterministic stand-in for an LLM.

The mock is a negative control, not a model of any population. Each question
gets a stable base opinion from a hash, and persona attributes add a further
hash shift. Nothing is fit to GSS or to the census. Aggregated mock answers
will not, except by chance, reproduce human subgroup gaps. Reports that use
this provider say so in the first screen.
"""

from __future__ import annotations

import hashlib

import numpy as np

from fidelitylab.models import Completion, RenderedPrompt

MOCK_MODEL = "mock-ordinal-hash-v1"


def _unit(*parts: str) -> float:
    digest = hashlib.sha256("\u241f".join(parts).encode()).digest()
    return int.from_bytes(digest[:8], "little") / 2**64


def _logits(prompt: RenderedPrompt) -> np.ndarray:
    keys = prompt.option_keys
    base = np.array([_unit(prompt.question_id, key, "base") - 0.5 for key in keys])
    logits = base * 3.0
    if prompt.mode == "persona":
        for name, value in sorted(prompt.attributes.items()):
            shift = np.array([_unit(prompt.question_id, key, name, value) - 0.5 for key in keys])
            logits = logits + 0.8 * shift
    return logits


def _softmax(logits: np.ndarray, temperature: float) -> np.ndarray:
    if temperature <= 0:
        peaked = np.zeros(logits.shape, dtype=np.float64)
        peaked[int(np.argmax(logits))] = 1.0
        return peaked
    scaled = logits / temperature
    scaled = scaled - float(scaled.max())
    weights = np.exp(scaled)
    return weights / float(weights.sum())


class MockProvider:
    name = "mock"
    model = MOCK_MODEL

    def __init__(self, *, temperature: float = 0.7) -> None:
        if temperature < 0:
            raise ValueError("temperature must be non-negative")
        self.temperature = temperature

    async def complete(self, prompt: RenderedPrompt, *, seed_key: str) -> Completion:
        probabilities = _softmax(_logits(prompt), self.temperature)
        digest = hashlib.sha256(seed_key.encode()).digest()
        rng = np.random.default_rng(int.from_bytes(digest[:8], "little"))
        index = int(rng.choice(len(prompt.option_keys), p=probabilities))
        choice = prompt.option_keys[index]
        option_probs = {
            key: float(probabilities[position]) for position, key in enumerate(prompt.option_keys)
        }
        return Completion(
            choice=choice,
            raw_text=choice,
            option_probs=option_probs,
            refusal=False,
        )
