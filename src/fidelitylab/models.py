"""Shared records: questions, personas, completions, and simulation runs."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def option_key(index: int) -> str:
    if index < 0 or index >= 26:
        raise ValueError("questions are limited to 26 options")
    return chr(ord("A") + index)


class Option(BaseModel):
    model_config = ConfigDict(frozen=True)

    key: str
    label: str
    code: int | None = None


class Question(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    text: str
    options: tuple[Option, ...]
    topic: str = ""

    def keys(self) -> list[str]:
        return [option.key for option in self.options]

    def labels(self) -> list[str]:
        return [option.label for option in self.options]

    def rank_of(self, key: str) -> int:
        for index, option in enumerate(self.options):
            if option.key == key:
                return index
        raise KeyError(key)


class Persona(BaseModel):
    model_config = ConfigDict(frozen=True)

    persona_id: str
    attributes: dict[str, str]


class Completion(BaseModel):
    model_config = ConfigDict(frozen=True)

    choice: str | None
    raw_text: str
    option_probs: dict[str, float] | None = None
    refusal: bool = False


class RenderedPrompt(BaseModel):
    model_config = ConfigDict(frozen=True)

    system: str
    user: str
    question_id: str
    option_keys: tuple[str, ...]
    option_labels: tuple[str, ...]
    persona_id: str
    attributes: dict[str, str]
    mode: Literal["persona", "default"]


class SimulationRun(BaseModel):
    """One panel's answers. ``answers[question_id]`` aligns with ``personas``."""

    metadata: dict[str, Any] = Field(default_factory=dict)
    personas: list[Persona]
    questions: list[Question]
    answers: dict[str, list[str | None]]
