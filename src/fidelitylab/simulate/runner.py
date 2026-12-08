"""Ask every persona every question, with a concurrency cap, retries, and a disk cache."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict

from fidelitylab.models import Completion, Persona, Question, RenderedPrompt, SimulationRun
from fidelitylab.providers.base import Provider, TransientProviderError
from fidelitylab.providers.openai_compat import OpenAICompatibleProvider
from fidelitylab.simulate.cache import ResponseCache, cache_key
from fidelitylab.simulate.prompts import PROMPT_VERSION, render_prompt


class SimConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    seed: int
    temperature: float = 0.7
    concurrency: int = 8
    max_retries: int = 4
    retry_base_delay_s: float = 0.5
    prompt_version: str = PROMPT_VERSION
    cache_path: Path


async def simulate(
    *,
    personas: list[Persona],
    questions: list[Question],
    provider: Provider,
    config: SimConfig,
    mode: str,
    metadata: dict[str, Any] | None = None,
) -> SimulationRun:
    if mode not in {"persona", "default"}:
        raise ValueError(f"unknown mode {mode!r}")
    if not personas or not questions:
        raise ValueError("simulate needs personas and questions")
    if isinstance(provider, OpenAICompatibleProvider):
        async with provider.make_client() as client:
            rows = await _gather(personas, questions, provider, config, mode, client)
    else:
        rows = await _gather(personas, questions, provider, config, mode, None)

    answers: dict[str, list[str | None]] = {
        question.id: [None] * len(personas) for question in questions
    }
    hits = 0
    misses = 0
    for index, question_id, completion, cached in rows:
        answers[question_id][index] = completion.choice
        if cached:
            hits += 1
        else:
            misses += 1
    meta: dict[str, Any] = dict(metadata or {})
    meta.update(
        {
            "mode": mode,
            "provider": provider.name,
            "model": provider.model,
            "seed": config.seed,
            "temperature": config.temperature,
            "prompt_version": config.prompt_version,
            "n_personas": len(personas),
            "n_questions": len(questions),
            "cache_hits": hits,
            "cache_misses": misses,
        }
    )
    return SimulationRun(
        metadata=meta,
        personas=list(personas),
        questions=list(questions),
        answers=answers,
    )


async def _gather(
    personas: list[Persona],
    questions: list[Question],
    provider: Provider,
    config: SimConfig,
    mode: str,
    client: httpx.AsyncClient | None,
) -> list[tuple[int, str, Completion, bool]]:
    cache = ResponseCache(config.cache_path)
    semaphore = asyncio.Semaphore(max(1, config.concurrency))

    async def one(
        index: int, persona: Persona, question: Question
    ) -> tuple[int, str, Completion, bool]:
        prompt = render_prompt(question, mode=mode, persona=persona)
        seed_key = (
            f"{config.seed}|{config.prompt_version}|{config.temperature}|"
            f"{mode}|{persona.persona_id}|{question.id}"
        )
        key = cache_key(
            provider=provider.name,
            model=provider.model,
            prompt_version=config.prompt_version,
            temperature=config.temperature,
            seed_key=seed_key,
            prompt=prompt,
        )
        cached = cache.get(key)
        if cached is not None:
            return (index, question.id, cached, True)
        async with semaphore:
            completion = await _with_retries(provider, prompt, seed_key, config, client)
        cache.put(key, completion)
        return (index, question.id, completion, False)

    tasks = [
        one(index, persona, question)
        for index, persona in enumerate(personas)
        for question in questions
    ]
    rows: list[tuple[int, str, Completion, bool]] = []
    total = len(tasks)
    completed = 0
    for future in asyncio.as_completed(tasks):
        rows.append(await future)
        completed += 1
        if total >= 200 and (completed % 250 == 0 or completed == total):
            print(f"  completed {completed}/{total}", flush=True)
    return rows


async def _with_retries(
    provider: Provider,
    prompt: RenderedPrompt,
    seed_key: str,
    config: SimConfig,
    client: httpx.AsyncClient | None,
) -> Completion:
    delay = config.retry_base_delay_s
    last: Exception | None = None
    for attempt in range(config.max_retries):
        try:
            if isinstance(provider, OpenAICompatibleProvider):
                completion = await provider.complete(prompt, seed_key=seed_key, client=client)
            else:
                completion = await provider.complete(prompt, seed_key=seed_key)
        except TransientProviderError as exc:
            last = exc
            if attempt == config.max_retries - 1:
                raise
            await asyncio.sleep(delay)
            delay *= 2
            continue
        if completion.choice is None and attempt < config.max_retries - 1:
            await asyncio.sleep(delay)
            delay *= 2
            continue
        return completion
    if last is not None:
        raise last
    raise TransientProviderError("retries exhausted")
