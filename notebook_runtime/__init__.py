"""Notebook runtime utilities — execution-control scaffolds for long-running notebooks.

Public surface:
    - Heartbeat:           context manager that prints "still alive" ticks
    - banner:              one-liner banner for log scannability
    - select_run_profile:  smoke/full MODE→limits resolver with announcement
    - setup_cache_root:    shared-cache directory scaffold with named subdirs
    - load_shared_config:  config.json loader (shared root + local fallback)
    - has_key:             check whether an optional API key is populated
    - check_cuda:          soft CUDA state probe (returns dict, never raises)
    - require_cuda:        hard CUDA enforcement (raises if unavailable)
    - NotebookBuilder:     surgical .ipynb cell editing via direct JSON manipulation

Patterns extracted from JHU AI Project 4 — a 188-cell RAG notebook with
multi-stage retrieval, 45-minute cold parses, and a smoke/full mode toggle.
Generic enough to drop into any notebook that has a fast/slow path or
long-running cells.
"""

from .heartbeat import Heartbeat, banner
from .run_modes import select_run_profile
from .cache_scaffold import setup_cache_root
from .config_loader import load_shared_config, has_key
from .gpu_preflight import check_cuda, require_cuda
from .notebook_builder import NotebookBuilder

__all__ = [
    "Heartbeat",
    "banner",
    "select_run_profile",
    "setup_cache_root",
    "load_shared_config",
    "has_key",
    "check_cuda",
    "require_cuda",
    "NotebookBuilder",
]
