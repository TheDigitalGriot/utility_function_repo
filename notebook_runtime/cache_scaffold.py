"""Shared on-disk cache scaffold for notebooks.

Pattern: a single CACHE_ROOT pathlib directory holds every notebook-side
cache (parsed PDFs, vector indices, model weights, run metadata) so that
expensive computations survive kernel restarts and version cuts.

When you copy a notebook to a new version directory, you keep pointing
the cache at the same shared root and the 45-minute cold parse becomes
a 0.1-second pickle-hydration warm load.

Usage:
    from pathlib import Path
    from notebook_runtime.cache_scaffold import setup_cache_root

    CACHE = setup_cache_root(
        Path("../../data/cache"),
        subdirs=["docling", "lancedb", "bm25s", "wandb", "hipporag"],
    )

    # CACHE is a dict[str, Path]:
    docling_cache = CACHE["docling"]      # Path("../../data/cache/docling")
    lance_dir     = CACHE["lancedb"]      # Path("../../data/cache/lancedb")

Origin: extracted from a JHU AI Project 4 RAG notebook where parsed-PDF
caches, vector DBs, and W&B run state needed to persist across notebook
version cuts (v1.5.0 → v1.5.1 → … → v1.6.1) without re-running the
expensive parse on every fresh kernel.
"""

from __future__ import annotations

from pathlib import Path


def setup_cache_root(
    root: Path | str,
    subdirs: list[str],
    *,
    quiet: bool = False,
) -> dict[str, Path]:
    """Create a cache root + named subdirectories; return a name→Path dict.

    Idempotent: re-running on an existing structure is safe — `mkdir`
    uses `exist_ok=True`. Does not delete anything.

    Parameters
    ----------
    root : Path | str
        The cache root directory. Created if it doesn't exist. Relative
        paths are resolved against the current working directory.
    subdirs : list[str]
        Subdirectory names to create under `root`. Each becomes a key
        in the returned dict.
    quiet : bool, default False
        Skip the announcement print. Useful for tests.

    Returns
    -------
    dict[str, Path]
        Mapping of subdir-name → absolute Path. The root itself is not
        included as a key (use the input `root` if you need it).

    Example
    -------
    >>> CACHE = setup_cache_root("/tmp/demo_cache", ["a", "b"])
      cache root: /tmp/demo_cache
      subdirs:    a, b
    >>> CACHE["a"]
    PosixPath('/tmp/demo_cache/a')
    """
    root = Path(root).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    resolved_root = root.resolve()

    paths: dict[str, Path] = {}
    for name in subdirs:
        p = root / name
        p.mkdir(parents=True, exist_ok=True)
        paths[name] = p

    if not quiet:
        print(f"  cache root: {resolved_root}")
        print(f"  subdirs:    {', '.join(subdirs)}")

    return paths
