"""YAML brief for a message test."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from fidelitylab.models import Option, Question


class OutcomeOption(BaseModel):
    model_config = ConfigDict(frozen=True)

    key: str
    label: str
    score: float


class Outcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str
    options: list[OutcomeOption] = Field(min_length=2)
    positive_at_least: float | None = None

    def score_of(self, key: str) -> float:
        for option in self.options:
            if option.key == key:
                return option.score
        raise KeyError(key)


class Message(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    text: str


class AudienceSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    population: Literal["uk_ons_2021_adults"]
    n_personas: int = Field(ge=1)
    seed: int = 0


class Brief(BaseModel):
    model_config = ConfigDict(frozen=True)

    client: str
    product: str
    disclaimer: str
    audience: AudienceSpec
    messages: list[Message] = Field(min_length=2, max_length=6)
    outcome: Outcome
    segments: list[str] = Field(min_length=1)

    def questions(self) -> list[Question]:
        options = tuple(
            Option(key=option.key, label=option.label) for option in self.outcome.options
        )
        return [
            Question(
                id=message.id,
                text=f"{message.text}\n\n{self.outcome.text}",
                options=options,
                topic="message",
            )
            for message in self.messages
        ]


def load_brief(path: Path) -> Brief:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path} did not contain a mapping")
    return Brief.model_validate(payload)
