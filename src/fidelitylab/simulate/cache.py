"""SQLite cache keyed by the full request identity, including prompt version and seed."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

from fidelitylab.models import Completion, RenderedPrompt


def cache_key(
    *,
    provider: str,
    model: str,
    prompt_version: str,
    temperature: float,
    seed_key: str,
    prompt: RenderedPrompt,
) -> str:
    payload = {
        "provider": provider,
        "model": model,
        "prompt_version": prompt_version,
        "temperature": temperature,
        "seed_key": seed_key,
        "system": prompt.system,
        "user": prompt.user,
        "question_id": prompt.question_id,
        "option_keys": list(prompt.option_keys),
        "mode": prompt.mode,
        "attributes": prompt.attributes,
        "persona_id": prompt.persona_id,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode()).hexdigest()


class ResponseCache:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS responses (
                    cache_key TEXT PRIMARY KEY,
                    response_json TEXT NOT NULL
                )
                """
            )

    def get(self, key: str) -> Completion | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT response_json FROM responses WHERE cache_key = ?",
                (key,),
            ).fetchone()
        if row is None:
            return None
        payload: dict[str, Any] = json.loads(row[0])
        return Completion.model_validate(payload)

    def put(self, key: str, completion: Completion) -> None:
        encoded = completion.model_dump_json()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO responses (cache_key, response_json)
                VALUES (?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET response_json = excluded.response_json
                """,
                (key, encoded),
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.execute("PRAGMA journal_mode=WAL")
        return connection
