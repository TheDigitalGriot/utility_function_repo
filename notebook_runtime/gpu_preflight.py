"""GPU preflight check for notebooks that require CUDA.

Pattern: halt loudly when CUDA is unavailable rather than silently falling
back to CPU. A "silent CPU fallback" on a notebook designed for an A100
typically means a multi-hour run produces unusable results — better to
fail fast at cell ~3 than discover the mistake at cell ~150.

Two entry points:
    - `require_cuda(...)`       raise + print versions + GPU name + VRAM
    - `check_cuda(...)`         return a dict describing GPU state, never raises

Usage:
    from notebook_runtime.gpu_preflight import require_cuda

    # Strict: raises RuntimeError if CUDA is unavailable
    info = require_cuda(
        reason="this notebook targets a Thunder Compute A100",
    )
    DEVICE = info["device"]  # "cuda"

    # Soft: returns a dict, caller decides what to do
    from notebook_runtime.gpu_preflight import check_cuda
    info = check_cuda()
    if info["cuda_available"]:
        DEVICE = "cuda"
    else:
        print("Falling back to CPU — expect 100x slowdown.")
        DEVICE = "cpu"

Origin: extracted from a JHU AI Project 4 RAG notebook that targets a
Thunder Compute A100; silent CPU fallback would have wasted hours of
compute budget on incorrect runs.
"""

from __future__ import annotations

from typing import Any


def check_cuda(*, quiet: bool = False) -> dict[str, Any]:
    """Return a dict describing the local CUDA state. Never raises.

    Parameters
    ----------
    quiet : bool, default False
        Skip the "Torch / GPU / VRAM" announcement print.

    Returns
    -------
    dict
        Keys:
          - cuda_available : bool
          - device         : "cuda" if available else "cpu"
          - torch_version  : str (the installed torch version)
          - cuda_version   : str | None (the CUDA runtime version torch was built against)
          - gpu_name       : str | None
          - vram_gb        : float | None (total VRAM in GB)

    Raises
    ------
    ImportError
        If torch is not installed.
    """
    try:
        import torch
    except ImportError as e:
        raise ImportError(
            "torch is not installed. `pip install torch` (with the right CUDA "
            "build for your driver) before running the preflight check."
        ) from e

    info: dict[str, Any] = {
        "cuda_available": torch.cuda.is_available(),
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "gpu_name": None,
        "vram_gb": None,
    }

    if info["cuda_available"]:
        info["gpu_name"] = torch.cuda.get_device_name(0)
        info["vram_gb"] = torch.cuda.get_device_properties(0).total_memory / 1e9

    if not quiet:
        print(f"Torch:       {info['torch_version']}  |  CUDA: {info['cuda_version']}")
        if info["cuda_available"]:
            print(f"GPU:         {info['gpu_name']}")
            print(f"VRAM total:  {info['vram_gb']:.1f} GB")
        else:
            print("GPU:         <none — CUDA unavailable>")

    return info


def require_cuda(*, reason: str = "", quiet: bool = False) -> dict[str, Any]:
    """Hard-require CUDA. Raise RuntimeError with a clear message if unavailable.

    Use as the first compute cell of any notebook that must run on GPU.
    Halts the kernel loudly rather than silently degrading to CPU.

    Parameters
    ----------
    reason : str, default ""
        Optional context appended to the error message — explains *why*
        this notebook needs CUDA (e.g. "targets a Thunder A100", "loads
        an 8B-parameter embedding model in FP16").
    quiet : bool, default False
        Skip the "Torch / GPU / VRAM" announcement print on success.

    Returns
    -------
    dict
        Same shape as `check_cuda()` (with `cuda_available=True` and
        `device="cuda"` guaranteed).

    Raises
    ------
    RuntimeError
        If `torch.cuda.is_available()` is False.

    Example
    -------
    >>> info = require_cuda(reason="loads Qwen3-VL-Embedding-8B in FP16 (~16GB VRAM)")
    Torch:       2.4.0  |  CUDA: 12.4
    GPU:         NVIDIA A100-SXM4-80GB
    VRAM total:  85.0 GB
    """
    info = check_cuda(quiet=quiet)
    if not info["cuda_available"]:
        msg = "GPU preflight failed: torch.cuda.is_available() is False."
        if reason:
            msg += f" Context: {reason}."
        msg += (
            " Halting rather than silently falling back to CPU — fix the GPU "
            "image / kernel binding before continuing."
        )
        raise RuntimeError(msg)
    return info
