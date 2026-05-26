"""Shared-root config.json loader with local fallback.

Pattern: API keys and other secrets live in a single canonical JSON file at
a shared location on the host (e.g. `~/data/config/config.json`), and every
notebook version directory reads from that one source instead of copying
secrets into per-version directories.

A local `./config.json` is preserved as a fallback so the notebook still
runs in standalone (zip-extracted) contexts or during a transition before
the shared location is set up.

Usage:
    from pathlib import Path
    from notebook_runtime.config_loader import load_shared_config

    # Default: try ../../data/config/config.json first, fall back to ./config.json
    config = load_shared_config()
    GROQ_API_KEY = config["GROQ_API_KEY"]

    # Custom search order:
    config = load_shared_config(candidates=[
        Path.home() / "data" / "config" / "config.json",
        Path("./config.json"),
    ])

    # With required keys (raises if any are missing or placeholder):
    config = load_shared_config(required=["GROQ_API_KEY"])

Origin: extracted from a JHU AI Project 4 RAG notebook where the host
(Thunder Compute) needed a single canonical secrets file at
`~/data/config/config.json` that survived notebook version cuts, with a
local `./config.json` fallback for laptop dev and zip-extracted runs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_CANDIDATES: list[Path] = [
    Path("../../data/config/config.json"),  # shared host location (parent-of-parent)
    Path("./config.json"),                   # local fallback (alongside the notebook)
]

# Common placeholder strings that should be treated as "not set"
PLACEHOLDER_VALUES: set[str] = {
    "",
    "PASTE_YOUR_API_KEY_HERE",
    "PASTE_YOUR_KEY_HERE",
    "YOUR_KEY_HERE",
    "REPLACE_ME",
    "not-set",
}


def load_shared_config(
    candidates: list[Path] | None = None,
    *,
    required: list[str] | None = None,
    quiet: bool = False,
) -> dict[str, Any]:
    """Load the first existing config.json from a search list.

    Parameters
    ----------
    candidates : list[Path] | None
        Search order of config paths. Defaults to
        `[Path("../../data/config/config.json"), Path("./config.json")]`.
        The first path that exists wins.
    required : list[str] | None
        Keys that must be present AND non-placeholder. Raises `KeyError`
        with a clear message if any required key is missing.
    quiet : bool, default False
        Skip the "Config source: ..." announcement print.

    Returns
    -------
    dict[str, Any]
        Parsed JSON content of the discovered config file.

    Raises
    ------
    FileNotFoundError
        If none of the candidate paths exist.
    KeyError
        If a `required` key is missing or set to a placeholder value.

    Example
    -------
    >>> config = load_shared_config(required=["GROQ_API_KEY"])
    Config source: /home/user/data/config/config.json
    >>> config["GROQ_API_KEY"]
    'gsk_...'
    """
    paths = candidates if candidates is not None else DEFAULT_CANDIDATES
    config_path = next((p for p in paths if Path(p).exists()), None)

    if config_path is None:
        raise FileNotFoundError(
            f"config.json not found in any of {[str(p) for p in paths]}. "
            "Place it at one of these locations or pass a custom `candidates` list."
        )

    if not quiet:
        print(f"Config source: {Path(config_path).resolve()}")

    with Path(config_path).open("r") as f:
        config = json.load(f)

    if required:
        missing: list[str] = []
        for key in required:
            value = config.get(key, "")
            if not value or value in PLACEHOLDER_VALUES:
                missing.append(key)
        if missing:
            raise KeyError(
                f"Required config keys are missing or set to placeholders: {missing}. "
                f"Edit {config_path} to populate them."
            )

    return config


def has_key(config: dict[str, Any], key: str) -> bool:
    """Return True if `key` is in `config` AND not set to a placeholder value.

    Useful for optional providers — checks whether you should enable
    a code path that depends on a specific API key being populated.

    Example
    -------
    >>> config = load_shared_config()
    >>> HAS_ANTHROPIC = has_key(config, "ANTHROPIC_API_KEY")
    >>> if HAS_ANTHROPIC:
    ...     run_anthropic_path()
    ... else:
    ...     run_fallback_path()
    """
    value = config.get(key, "")
    return bool(value) and value not in PLACEHOLDER_VALUES
