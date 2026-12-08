"""Locate the repository root when commands are run from a checkout."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    """Return the checkout that contains this package.

    Walks upward from the working directory first, so a developer can run the
    CLI from a subdirectory. Falls back to the path implied by an editable
    install (``src/fidelitylab/paths.py``).
    """
    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / "pyproject.toml").is_file() and (
            candidate / "src" / "fidelitylab"
        ).is_dir():
            return candidate
    return Path(__file__).resolve().parents[2]
