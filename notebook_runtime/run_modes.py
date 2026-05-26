"""Smoke vs full run-mode scaffold for notebooks.

Pattern: one MODE string (e.g. "smoke" or "full") indexes into a dict of
per-mode limit profiles, and `select_run_profile()` resolves it into the
active profile while printing a banner so you can see what's about to run
before any expensive cell fires.

This is the cheapest possible developer-ergonomics scaffold for notebooks
that have an expensive "real" path and a fast "validate every cell runs"
path. Flip one constant at the top of the notebook to switch between them.

Usage:
    from notebook_runtime.run_modes import select_run_profile

    PROFILES = {
        "smoke": {"n_samples": 100, "n_repeats": 1, "skip_expensive_step": True},
        "full":  {"n_samples": None, "n_repeats": 3, "skip_expensive_step": False},
    }

    MODE = "smoke"
    RUN_LIMITS = select_run_profile(MODE, PROFILES, label="JHU P4 v1.6.1")

    # ...later in the notebook...
    if not RUN_LIMITS["skip_expensive_step"]:
        run_expensive_step()
    n = RUN_LIMITS["n_samples"]

Origin: extracted from a JHU AI Project 4 RAG notebook where cold runs took
~90-150 minutes and a "smoke" mode (1 PDF, 1 RAGAS repeat, skip Cognee index)
brought iteration time down to ~10-15 minutes for end-to-end cell validation
before flipping to "full" for the rubric-grade run.
"""

from __future__ import annotations

from typing import Any


def select_run_profile(
    mode: str,
    profiles: dict[str, dict[str, Any]],
    *,
    label: str = "run",
    quiet: bool = False,
) -> dict[str, Any]:
    """Resolve a MODE string to its limits profile, validate, and announce it.

    Parameters
    ----------
    mode : str
        The active mode key (e.g. "smoke", "full"). Must be a key in `profiles`.
    profiles : dict[str, dict]
        Mapping of mode-name → limits dict. Each value is the active
        configuration for that mode.
    label : str, default "run"
        Optional descriptive label printed in the banner (e.g. notebook
        version, project name) — helps when scanning logs across runs.
    quiet : bool, default False
        Skip the banner print. Useful for tests or when wrapping in your
        own announcement.

    Returns
    -------
    dict
        The selected profile dict (same object as `profiles[mode]`).

    Raises
    ------
    ValueError
        If `mode` is not in `profiles`.

    Example
    -------
    >>> PROFILES = {"smoke": {"n": 1}, "full": {"n": 100}}
    >>> select_run_profile("smoke", PROFILES, label="demo")
    ========================================================================
      demo  |  MODE='smoke'  |  limits={'n': 1}
    ========================================================================
    {'n': 1}
    """
    if mode not in profiles:
        available = sorted(profiles)
        raise ValueError(
            f"Unknown mode {mode!r}. Available profiles: {available}"
        )

    profile = profiles[mode]

    if not quiet:
        rule = "=" * 72
        print(f"\n{rule}")
        print(f"  {label}  |  MODE={mode!r}  |  limits={profile}")
        print(f"{rule}")

    return profile
