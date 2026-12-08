"""OpenAI-compatible chat completions.

The adapter speaks the ``/chat/completions`` shape and nothing vendor-specific
beyond that. Set ``FIDELITY_BASE_URL`` for a proxy or a non-OpenAI host.
One sample is taken per persona. Token log-probabilities are the better
estimator when an API exposes them; this client does not depend on that
extension, because support is uneven across compatible servers.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from fidelitylab.models import Completion, RenderedPrompt
from fidelitylab.providers.base import ProviderError, TransientProviderError
from fidelitylab.simulate.prompts import parse_choice

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
RETRYABLE_STATUS = frozenset({408, 409, 429, 500, 502, 503, 504})


def resolve_api_key() -> str | None:
    for name in ("FIDELITY_API_KEY", "OPENAI_API_KEY"):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None


def resolve_model() -> str:
    return os.environ.get("FIDELITY_MODEL", "").strip() or DEFAULT_MODEL


def resolve_base_url() -> str:
    return os.environ.get("FIDELITY_BASE_URL", "").strip() or DEFAULT_BASE_URL


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        temperature: float = 0.0,
        timeout_s: float = 45.0,
    ) -> None:
        if not api_key:
            raise ProviderError(
                "No API key. Set FIDELITY_API_KEY or OPENAI_API_KEY, or pass --dry-run."
            )
        self.model = model
        self.temperature = temperature
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s

    def make_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self._base_url,
            timeout=self._timeout_s,
            headers={"Authorization": f"Bearer {self._api_key}"},
        )

    async def complete(
        self,
        prompt: RenderedPrompt,
        *,
        seed_key: str,
        client: httpx.AsyncClient | None = None,
    ) -> Completion:
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": 24,
            "messages": [
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
        }
        # Compatible servers differ on whether `seed` is accepted. Send a
        # stable integer when we can; a 400 that mentions seed is retried once
        # without it by the caller only if we raise Transient. Unknown 400s
        # are permanent so a bad request is not hammered.
        payload["seed"] = _seed_int(seed_key)
        response = await self._post(payload, client)
        if response.status_code == 400 and "seed" in response.text.lower():
            payload.pop("seed", None)
            response = await self._post(payload, client)
        if response.status_code >= 400:
            detail = response.text[:180].replace("\n", " ")
            raise ProviderError(f"HTTP {response.status_code}: {detail}")
        text = _message_text(response.json())
        choice = parse_choice(text, prompt.option_keys, prompt.option_labels)
        return Completion(choice=choice, raw_text=text, option_probs=None, refusal=choice is None)

    async def _post(
        self, payload: dict[str, Any], client: httpx.AsyncClient | None
    ) -> httpx.Response:
        if client is None:
            async with self.make_client() as owned:
                return await self._send(owned, payload)
        return await self._send(client, payload)

    async def _send(self, client: httpx.AsyncClient, payload: dict[str, Any]) -> httpx.Response:
        try:
            response = await client.post("/chat/completions", json=payload)
        except httpx.TimeoutException as exc:
            raise TransientProviderError("request timed out") from exc
        except httpx.TransportError as exc:
            raise TransientProviderError("transport error") from exc
        if response.status_code in RETRYABLE_STATUS:
            raise TransientProviderError(f"HTTP {response.status_code}")
        if response.status_code == 400:
            return response
        if response.status_code >= 400:
            detail = response.text[:180].replace("\n", " ")
            raise ProviderError(f"HTTP {response.status_code}: {detail}")
        return response


def _seed_int(seed_key: str) -> int:
    import hashlib

    digest = hashlib.sha256(seed_key.encode()).digest()
    return int.from_bytes(digest[:4], "little") & 0x7FFFFFFF


def _message_text(payload: dict[str, Any]) -> str:
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("response did not contain a chat message") from exc
    if content is None:
        return ""
    if not isinstance(content, str):
        raise ProviderError("response message content was not text")
    return content
