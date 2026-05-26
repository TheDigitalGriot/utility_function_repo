# utility_function_repo

A library of Python utility functions for Jupyter notebooks and ML projects.

## Modules

### `analysis/`
Analytical utilities for ML notebooks.
- `stats_test.py` — statistical test helpers
- `find_kmeans_knee.py` — kmeans k-selection via the kneed library

### `data_preprocessing/`
Data cleaning and preprocessing helpers.
- `cap_outliers.py` — IQR-based outlier capping
- `clean_categorical.py` — categorical column cleanup
- `df_registry.py` — minimalist DataFrame registry for lineage tracking
- `impute_signflip.py` — sign-flip imputation with tests
- `missingness_report.py` — null-value summary report
- `normalize_metrics.py` — metric normalisation helper

### `plotting/`
Visualization utilities.
- `ecdf.py` — empirical cumulative distribution function plot

### `notebook_runtime/`
Execution-control scaffolds for long-running Jupyter notebooks (smoke/full
mode toggle, heartbeat ticks for long cells, shared-root cache + config
loaders). Extracted from a JHU AI Project 4 RAG notebook. See
[`notebook_runtime/README.md`](notebook_runtime/README.md) for details.

### `claude_skills/`
Reusable Claude Code skills for JHU notebook workflows (markdown header
styling + chart extraction for READMEs). Each skill is a self-contained
`SKILL.md` + `scripts/` pair; the scripts are stdlib-only CLIs you can run
directly without Claude Code. See
[`claude_skills/README.md`](claude_skills/README.md) for installation and
usage.
