# `claude_skills/`

Claude Code skills used in the JHU AI certificate program workflow. Each skill
is a self-contained directory with a `SKILL.md` (Claude's trigger metadata +
operating instructions) and a `scripts/` folder of standalone Python scripts.

The skills are usable in three ways, in increasing order of integration:

1. **Run the scripts directly** — every script is stdlib-only and CLI-driven.
   No Claude Code required.
2. **Read the SKILL.md as documentation** — describes the workflow, edge
   cases, and design rationale of each tool.
3. **Install as Claude Code skills** — copy each directory into your local
   skills folder and Claude Code will auto-discover them.

## Installation as Claude Code skills

```bash
# Symlink (recommended — keeps the repo as the source of truth)
ln -s "$(pwd)/claude_skills/jhu-notebook-chart-extractor"  ~/.claude/skills/
ln -s "$(pwd)/claude_skills/jhu-notebook-styler"           ~/.claude/skills/

# …or copy if you prefer a snapshot
cp -r claude_skills/jhu-notebook-chart-extractor ~/.claude/skills/
cp -r claude_skills/jhu-notebook-styler          ~/.claude/skills/
```

## Skills in this folder

### `jhu-notebook-styler/`

Applies a three-tier blue color hierarchy to markdown headers in a completed
Jupyter notebook (H1 dark blue, H2 medium blue, H3 light italic blue). Idempotent
— safe to run multiple times. Used as the final polish step before exporting
to HTML for submission.

```bash
python3 claude_skills/jhu-notebook-styler/scripts/style_notebook.py \
    completed.ipynb final.ipynb
```

### `jhu-notebook-chart-extractor/`

Walks a completed `.ipynb` and writes every embedded `image/png` output to a
target folder as standalone files, named from the most specific title it can
find (`plt.suptitle` → `plt.title` → `ax.set_title` → nearest markdown
header). Produces a TSV manifest so you can audit how each filename was
derived. Used to populate the `charts/` directory of a JHU project's
README/landing repo.

```bash
python3 claude_skills/jhu-notebook-chart-extractor/scripts/extract_charts.py \
    final.ipynb /path/to/repo/charts/
```

## Workflow these support

```bash
# 1. Style the headers in the completed notebook
python3 claude_skills/jhu-notebook-styler/scripts/style_notebook.py \
    assignment_completed.ipynb assignment_final.ipynb

# 2. Export to HTML (the actual JHU submission format)
jupyter nbconvert --to html assignment_final.ipynb

# 3. Extract charts for the README of the project landing repo
python3 claude_skills/jhu-notebook-chart-extractor/scripts/extract_charts.py \
    assignment_final.ipynb /path/to/landing-repo/charts/
```

## Dependencies

Both scripts are **stdlib-only**. No `pip install` required.
