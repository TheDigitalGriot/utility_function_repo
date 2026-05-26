---
name: jhu-notebook-chart-extractor
description: Extract image/png outputs from a completed Jupyter notebook into a charts/ directory with descriptive, slug-based filenames. Use when adding chart images to a README.md or landing page that needs notebook figures as standalone files — typical workflow after running /jhu-notebook-styler and before publishing a project repo. Triggers on phrases like "extract charts from the notebook", "pull the figures out of the ipynb", "make the chart PNGs for the README", "get the images out of <notebook>", or "rebuild the charts/ folder".
---

# JHU Notebook Chart Extractor

Walks a completed `.ipynb` and writes every embedded `image/png` output to a target folder as standalone files, named from the most specific title it can find. Pairs with `jhu-notebook-styler` — styler colors the headers, this extractor publishes the charts.

## Why this exists

JHU project READMEs (and the `JHU-AI-P2` / `JHU-AI-P3` style of repo) reference charts as `charts/NN_*.png` so the README renders cleanly on GitHub. Manually screenshotting figures from a 197-cell notebook is slow and brittle — this script does it deterministically in seconds.

It produces filenames that are descriptive enough to map straight into README sections without renaming, and a TSV manifest so you can audit how each filename was derived.

## How to use

```bash
python3 ~/.claude/skills/jhu-notebook-chart-extractor/scripts/extract_charts.py \
    /path/to/notebook.ipynb \
    /path/to/repo/charts/
```

Default output directory if you omit the second argument: `<notebook_dir>/charts/`.

Add `--dry-run` to preview the filenames before writing anything.

## Filename strategy

For each `image/png` output, the script picks a label using this priority:

| # | Source | Example match |
|:-:|:-------|:-------------|
| 1 | `plt.suptitle("...")` | overall figure title — most specific |
| 2 | `plt.title("...")` | single-figure title |
| 3 | `ax.set_title("...")` / `axes[i].set_title("...")` | first subplot title |
| 4 | Nearest preceding markdown header | last-resort fallback |

If multiple charts in the notebook produce the same slug (very common for "Checking Training and Validation Performance" cells that fire once per model), the script:

1. **Walks back through preceding markdown headers** for a model-name token (Simple ANN, Optimized ANN, VGG-16 + FF, etc.) and prefixes the label with it.
2. If duplicates remain, appends `_1`, `_2`, ... numerically.

The result is filenames like `18_vgg_16_ff_loss_curve.png` instead of two duplicate `09_checking_training_and_validation_performance.png` files.

## Output

```
charts/
├── 01_display_the_no_of_images_available_in_each_folder.png
├── 02_random_sample_mri_images_per_class.png
├── ...
├── 26_keras_winner_reliability_diagrams_before_vs_after_temperatur.png
└── _manifest.tsv      # index | filename | source_cell | label_source | label
```

The manifest lets you audit any unexpected name and confirm which heuristic produced it (`suptitle`, `title`, `set_title`, `markdown_header`, `markdown_header+model_ctx`, or `fallback`).

## Workflow with the rest of the toolkit

```bash
# 1. Style the headers (jhu-notebook-styler)
python3 ~/.claude/skills/jhu-notebook-styler/scripts/style_notebook.py \
    completed.ipynb final.ipynb

# 2. Export the styled notebook to HTML (the actual JHU submission)
jupyter nbconvert --to html final.ipynb

# 3. Extract charts for the README/landing repo
python3 ~/.claude/skills/jhu-notebook-chart-extractor/scripts/extract_charts.py \
    final.ipynb /path/to/repo/charts/

# 4. Reference them in README.md
#    <img src="charts/18_vgg_16_ff_loss_curve.png" />
```

## Edge cases

- **No PNG outputs**: prints `no image/png outputs found` and exits 0. Common cause: the notebook was never executed.
- **Title with embedded HTML/LaTeX**: the slugifier strips tags and non-alphanumeric chars, so `Δ-loss <em>(val)</em>` becomes `loss_val`.
- **Subplot-only figures**: the first `set_title` wins. If you want a different one, set `plt.suptitle(...)` in the notebook before re-running.
- **Re-runs**: idempotent — overwrites existing files and rewrites the manifest. Doesn't delete files that were renamed across runs (clean the directory first if you want a strict mirror).

## Adding new title-source heuristics

Edit `scripts/extract_charts.py`:

- **New title regex**: append to `TITLE_PATTERNS` (kept in priority order).
- **New model-context keyword**: extend the keyword list inside `collect_model_context()` — current set covers ANN/VGG/CNN/Transformer/ResNet/EfficientNet/ConvNeXt/Winner.

Both edits keep the script under 250 lines and free of any non-stdlib imports.
