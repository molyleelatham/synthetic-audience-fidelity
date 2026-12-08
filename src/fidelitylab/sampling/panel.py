"""Draw a finite persona panel from a joint distribution."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from fidelitylab.models import Persona
from fidelitylab.sampling.raking import Margin, RakeError

FloatArray = NDArray[np.float64]


def sample_personas(
    weights: FloatArray,
    margins: list[Margin],
    *,
    n: int,
    seed: int,
    id_prefix: str,
) -> list[Persona]:
    if n < 1:
        raise RakeError("panel size must be positive")
    shape = tuple(len(margin.categories) for margin in margins)
    if tuple(weights.shape) != shape:
        raise RakeError(f"weights shape {weights.shape} does not match margins {shape}")
    flat = np.asarray(weights, dtype=np.float64).ravel()
    total = float(flat.sum())
    if total <= 0:
        raise RakeError("cannot sample from an empty joint")
    probabilities = flat / total
    rng = np.random.default_rng(seed)
    drawn = rng.choice(probabilities.size, size=n, replace=True, p=probabilities)
    coords = np.unravel_index(drawn, shape)
    personas: list[Persona] = []
    for index in range(n):
        attributes: dict[str, str] = {}
        for axis, margin in enumerate(margins):
            level = int(coords[axis][index])
            attributes[margin.name] = margin.categories[level]
        personas.append(Persona(persona_id=f"{id_prefix}{index:05d}", attributes=attributes))
    return personas


def achieved_margin_error(personas: list[Persona], margins: list[Margin]) -> dict[str, float]:
    """Largest absolute gap between the sample share and the target, by margin."""
    if not personas:
        raise RakeError("cannot score an empty panel")
    n = len(personas)
    errors: dict[str, float] = {}
    for margin in margins:
        counts = dict.fromkeys(margin.categories, 0)
        for persona in personas:
            level = persona.attributes.get(margin.name)
            if level not in counts:
                raise RakeError(f"persona {persona.persona_id} has unknown {margin.name}={level!r}")
            counts[level] += 1
        errors[margin.name] = max(
            abs(counts[category] / n - target)
            for category, target in zip(margin.categories, margin.targets, strict=True)
        )
    return errors


def total_variation(left: FloatArray, right: FloatArray) -> float:
    """Half the L1 distance between two arrays on the same support, after normalising."""
    left_arr = np.asarray(left, dtype=np.float64)
    right_arr = np.asarray(right, dtype=np.float64)
    if left_arr.shape != right_arr.shape:
        raise ValueError(f"shape mismatch: {left_arr.shape} vs {right_arr.shape}")
    left_total = float(left_arr.sum())
    right_total = float(right_arr.sum())
    if left_total <= 0 or right_total <= 0:
        raise ValueError("total variation needs positive mass on both sides")
    return float(0.5 * np.abs(left_arr / left_total - right_arr / right_total).sum())
