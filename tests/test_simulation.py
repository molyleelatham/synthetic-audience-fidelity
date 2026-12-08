from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from fidelitylab.models import Completion, Option, Persona, Question
from fidelitylab.providers.base import TransientProviderError
from fidelitylab.providers.mock import MockProvider
from fidelitylab.simulate.cache import ResponseCache, cache_key
from fidelitylab.simulate.prompts import PROMPT_VERSION, parse_choice, render_prompt
from fidelitylab.simulate.runner import SimConfig, simulate


def _question() -> Question:
    return Question(
        id="q1",
        text="How is it?",
        options=(
            Option(key="A", label="Good"),
            Option(key="B", label="Bad"),
        ),
    )


def test_parser_accepts_a_letter_or_an_exact_label() -> None:
    keys = ("A", "B", "C")
    labels = ("Very happy", "Pretty happy", "Not too happy")
    assert parse_choice("B", keys, labels) == "B"
    assert parse_choice("answer: c.", keys, labels) == "C"
    assert parse_choice("Very happy", keys, labels) == "A"
    assert parse_choice("I will not answer", keys, labels) is None
    assert parse_choice("", keys, labels) is None


def test_persona_prompt_contains_the_profile_and_default_does_not() -> None:
    question = _question()
    persona = Persona(persona_id="p1", attributes={"age_band": "35-49", "sex": "female"})
    persona_prompt = render_prompt(question, mode="persona", persona=persona)
    default_prompt = render_prompt(question, mode="default", persona=persona)
    assert "35-49" in persona_prompt.user
    assert "35-49" not in default_prompt.user
    assert persona_prompt.mode == "persona"
    assert default_prompt.attributes == {}


def test_cache_round_trip_and_key_changes_with_prompt_version(tmp_path: Path) -> None:
    question = _question()
    persona = Persona(persona_id="p1", attributes={"sex": "male"})
    prompt = render_prompt(question, mode="persona", persona=persona)
    cache = ResponseCache(tmp_path / "cache.sqlite")
    key = cache_key(
        provider="mock",
        model="m",
        prompt_version=PROMPT_VERSION,
        temperature=0.7,
        seed_key="seed",
        prompt=prompt,
    )
    other = cache_key(
        provider="mock",
        model="m",
        prompt_version="v-next",
        temperature=0.7,
        seed_key="seed",
        prompt=prompt,
    )
    assert key != other
    assert cache.get(key) is None
    cache.put(key, Completion(choice="A", raw_text="A", refusal=False))
    loaded = cache.get(key)
    assert loaded is not None
    assert loaded.choice == "A"


def test_mock_is_deterministic_and_persona_shifts_the_distribution() -> None:
    provider = MockProvider(temperature=0.7)
    question = _question()
    bare = render_prompt(question, mode="default", persona=None)
    young = render_prompt(
        question,
        mode="persona",
        persona=Persona(persona_id="a", attributes={"age_band": "18-34"}),
    )
    old = render_prompt(
        question,
        mode="persona",
        persona=Persona(persona_id="b", attributes={"age_band": "65+"}),
    )

    async def run() -> None:
        first = await provider.complete(bare, seed_key="s")
        second = await provider.complete(bare, seed_key="s")
        assert first.choice == second.choice
        assert first.option_probs == second.option_probs
        young_probs = (await provider.complete(young, seed_key="s")).option_probs
        old_probs = (await provider.complete(old, seed_key="s")).option_probs
        assert young_probs != old_probs
        assert young_probs != first.option_probs

    asyncio.run(run())


def test_runner_retries_transient_errors_and_then_uses_the_cache(tmp_path: Path) -> None:
    class Flaky:
        name = "flaky"
        model = "flaky-1"

        def __init__(self) -> None:
            self.calls = 0

        async def complete(self, prompt: object, *, seed_key: str) -> Completion:
            del prompt, seed_key
            self.calls += 1
            if self.calls < 3:
                raise TransientProviderError("busy")
            return Completion(choice="A", raw_text="A", refusal=False)

    provider = Flaky()
    personas = [Persona(persona_id="p0", attributes={})]
    config = SimConfig(
        seed=1,
        temperature=0.0,
        max_retries=4,
        retry_base_delay_s=0.0,
        cache_path=tmp_path / "cache.sqlite",
    )
    first = asyncio.run(
        simulate(
            personas=personas,
            questions=[_question()],
            provider=provider,
            config=config,
            mode="default",
        )
    )
    assert provider.calls == 3
    assert first.answers["q1"] == ["A"]
    assert first.metadata["cache_misses"] == 1
    second = asyncio.run(
        simulate(
            personas=personas,
            questions=[_question()],
            provider=provider,
            config=config,
            mode="default",
        )
    )
    assert provider.calls == 3
    assert second.metadata["cache_hits"] == 1
    assert second.metadata["cache_misses"] == 0


def test_mock_run_is_reproducible(tmp_path: Path) -> None:
    question = _question()
    personas = [
        Persona(persona_id=f"p{index}", attributes={"sex": "female" if index % 2 == 0 else "male"})
        for index in range(5)
    ]

    def once(path: Path) -> list[str | None]:
        run = asyncio.run(
            simulate(
                personas=personas,
                questions=[question],
                provider=MockProvider(temperature=0.7),
                config=SimConfig(seed=4, temperature=0.7, cache_path=path, retry_base_delay_s=0.0),
                mode="persona",
            )
        )
        return run.answers["q1"]

    assert once(tmp_path / "a.sqlite") == once(tmp_path / "b.sqlite")


@pytest.mark.parametrize("mode", ["persona", "default"])
def test_runner_rejects_an_empty_panel(mode: str) -> None:
    with pytest.raises(ValueError):
        asyncio.run(
            simulate(
                personas=[],
                questions=[_question()],
                provider=MockProvider(),
                config=SimConfig(seed=0, cache_path=Path("unused.sqlite")),
                mode=mode,
            )
        )
