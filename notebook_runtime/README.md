# `notebook_runtime/`

Execution-control scaffolds for long-running Jupyter notebooks. Pulled out of a
JHU AI Project 4 RAG notebook (188 cells, 45-minute cold PDF parse, 90+ minute
full runs) where the dev loop was slow and the kernel-busy spinner made it
impossible to tell whether a cell had hung.

| File | What it does |
|------|--------------|
| `heartbeat.py` | `Heartbeat` context manager that prints "still alive" ticks every N seconds during long-running cells. Includes `banner()` for scannable log section markers. |
| `run_modes.py` | `select_run_profile()` — a smoke vs full MODE→limits resolver that announces the active profile before any expensive cell fires. |
| `cache_scaffold.py` | `setup_cache_root()` — creates a shared on-disk cache root with named subdirectories so expensive intermediate artifacts survive kernel restarts and notebook version cuts. |
| `config_loader.py` | `load_shared_config()` — loads a JSON config (typically API keys) from a shared root location with a local-directory fallback, so secrets live in one canonical place across notebook version cuts. |
| `gpu_preflight.py` | `require_cuda()` / `check_cuda()` — halt loudly if CUDA is unavailable rather than silently falling back to CPU. Prints torch + CUDA versions, GPU name, VRAM total on success. |
| `notebook_builder.py` | `NotebookBuilder` — surgical `.ipynb` cell editing via direct JSON manipulation. Workaround for notebooks that have no cell metadata IDs (the case for most assignment templates), where standard cell-ID-keyed editors misroute edits. CLI: `python -m notebook_runtime.notebook_builder <nb> dump\|verify`. |

## Quick usage

```python
from pathlib import Path
from notebook_runtime import (
    Heartbeat,
    banner,
    select_run_profile,
    setup_cache_root,
    load_shared_config,
    has_key,
    require_cuda,
)

# 1. Hard-require GPU before any expensive cell runs
gpu = require_cuda(reason="loads an 8B-parameter embedding model in FP16")
DEVICE = gpu["device"]   # "cuda" guaranteed

# 2. Load API keys from a shared root with local fallback
config = load_shared_config(required=["GROQ_API_KEY"])
GROQ_API_KEY = config["GROQ_API_KEY"]
HAS_ANTHROPIC = has_key(config, "ANTHROPIC_API_KEY")  # optional provider check

# 3. Pick a mode and resolve its limits
PROFILES = {
    "smoke": {"n_samples": 100, "n_repeats": 1, "skip_expensive_step": True},
    "full":  {"n_samples": None, "n_repeats": 3, "skip_expensive_step": False},
}
RUN_LIMITS = select_run_profile("smoke", PROFILES, label="my-notebook v0.1")

# 4. Set up a shared cache scaffold next to the shared config
CACHE = setup_cache_root(
    Path("../../data/cache"),
    subdirs=["raw_parses", "vector_indices", "model_weights"],
)

# 5. Wrap any long-running cell so it visibly proves it's alive
banner("Stage 1 — Heavy parse")
with Heartbeat("PDF parse", interval=30):
    parse_results = expensive_parse(input_paths)
```

## Authoring notebooks programmatically

`NotebookBuilder` is for editing `.ipynb` JSON directly when standard
cell-ID-keyed editors fail (most assignment templates ship with no cell
metadata IDs, so editors that key off `cell_id` misroute edits into the
wrong cells).

```python
from notebook_runtime import NotebookBuilder

nb = NotebookBuilder("solution.ipynb")

# Fill an empty code cell at index 22
nb.set_source(22, '''
for cls in classes:
    print(f"{cls}: {len(os.listdir(os.path.join(path, cls)))}")
'''.strip())

# Insert a markdown observation cell right after
nb.insert_md_after(22, '''**Observations:**
- **Finding 1** — specific value and implication.
- **Finding 2** — business implication.''')

# Insertions shift subsequent indices — use nb.offset to track
nb.set_source(24 + nb.offset, '# next code cell…')

nb.save()
```

CLI:
```bash
python -m notebook_runtime.notebook_builder my-notebook.ipynb dump      # print structure
python -m notebook_runtime.notebook_builder my-notebook.ipynb verify    # check integrity
```

## The shared-root pattern (config + caches)

The recommended layout when iterating across many notebook version cuts:

```
~/data/                         # shared root on the host
├── config/
│   └── config.json             # API keys, one canonical copy
└── cache/                      # everything expensive that should survive a version cut
    ├── raw_parses/
    ├── vector_indices/
    ├── model_weights/
    └── wandb/                  # run metadata + artifact cache

solution/
├── notebook-v1.5.0.ipynb       # cuts a new version here…
├── notebook-v1.5.1.ipynb       # …and another here…
└── notebook-v1.6.1.ipynb       # …all pointing at the same ~/data/ root
```

The notebook references `../../data/config/config.json` and `../../data/cache/`,
which resolves to `~/data/` if you keep the `solution/` directory two levels
deep under your home. On a different host you change one path and every
version directory follows.

`load_shared_config()` and `setup_cache_root()` are the two helpers that
implement this pattern. Both fall back gracefully to local-directory layouts
during transitions or in standalone (zip-extracted) contexts.

## Why each piece is here

**`Heartbeat`** — Jupyter shows a busy spinner during long cells but no
elapsed-time output. After 10 minutes of staring at it you start asking "is it
hung?" The heartbeat ticks every 30s by default, prints `m{m}s{s}s elapsed`,
and on exit prints the final wall-clock total. The thread is a daemon, so a
killed kernel doesn't leave it dangling.

**`select_run_profile`** — the smoke/full pattern is the smallest possible
ergonomics win for notebooks with a fast and slow path. Flip one constant
at the top, get a banner-printed announcement of what's about to run, and
every downstream cell reads from `RUN_LIMITS[...]` instead of hardcoded
constants. Makes it impossible to forget you're in smoke mode when you
think you're submitting.

**`setup_cache_root`** — when you cut a new version of a notebook (e.g.
v1.5.0 → v1.5.1 → … → v1.6.1) you typically want the expensive parses,
vector indices, and W&B run metadata to survive the version cut. Pointing
every cache at a single shared root (e.g. `~/data/cache/`) on the host
means a 45-minute cold parse becomes a 0.1-second pickle-hydration warm
load on the next version.

## Stdlib only

No third-party dependencies. Drop the module anywhere on `PYTHONPATH` and
import directly.
