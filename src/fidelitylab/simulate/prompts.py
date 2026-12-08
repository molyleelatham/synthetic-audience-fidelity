"""Prompt text and the strict option parser. Bump PROMPT_VERSION when the wording changes."""

from __future__ import annotations

import re

from fidelitylab.models import Persona, Question, RenderedPrompt

PROMPT_VERSION = "v1"

_SYSTEM_PERSONA = (
    "You are role-playing one survey respondent. "
    "Answer as that person would, not as an assistant. "
    "Reply with only the letter of the option you choose."
)
_SYSTEM_DEFAULT = "Answer the survey question. Reply with only the letter of the option you choose."

_LETTER = re.compile(r"\b([A-Za-z])\b")


def render_prompt(
    question: Question,
    *,
    mode: str,
    persona: Persona | None,
) -> RenderedPrompt:
    if mode not in {"persona", "default"}:
        raise ValueError(f"unknown prompt mode {mode!r}")
    if mode == "persona":
        if persona is None:
            raise ValueError("persona mode requires a persona")
        system = _SYSTEM_PERSONA
        profile = ["Respondent profile:"]
        for name, value in persona.attributes.items():
            profile.append(f"- {name.replace('_', ' ')}: {value}")
        profile_block = "\n".join(profile) + "\n\n"
        persona_id = persona.persona_id
        attributes = dict(persona.attributes)
    else:
        system = _SYSTEM_DEFAULT
        profile_block = ""
        persona_id = persona.persona_id if persona is not None else "default"
        attributes = {}
    options = "\n".join(f"{option.key}. {option.label}" for option in question.options)
    user = f"{profile_block}{question.text}\n\n{options}\n\nReply with one letter."
    return RenderedPrompt(
        system=system,
        user=user,
        question_id=question.id,
        option_keys=tuple(question.keys()),
        option_labels=tuple(question.labels()),
        persona_id=persona_id,
        attributes=attributes,
        mode="persona" if mode == "persona" else "default",
    )


def parse_choice(
    text: str, option_keys: tuple[str, ...] | list[str], option_labels: tuple[str, ...] | list[str]
) -> str | None:
    """Return the option key, or None when the reply is not one of the options."""
    keys = [key.upper() for key in option_keys]
    allowed = set(keys)
    for match in _LETTER.finditer(text):
        letter = match.group(1).upper()
        if letter in allowed:
            return letter
    folded = text.strip().casefold()
    if not folded:
        return None
    for key, label in zip(keys, option_labels, strict=True):
        if folded == label.casefold():
            return key
    return None
