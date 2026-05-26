#!/usr/bin/env python3
"""JHU Notebook Chart Extractor.

Walks a completed Jupyter notebook and writes every embedded image/png
output to a target directory with descriptive, slug-based filenames.
Designed to feed README.md / project landing pages with notebook
figures as standalone PNG files — no manual screenshotting.

Usage:
  python extract_charts.py input.ipynb [charts_dir]
  python extract_charts.py input.ipynb --out charts/ --dry-run

Filename strategy (most specific wins):
  1. plt.suptitle("...")           overall figure title (highest priority)
  2. plt.title("...")               single-figure title
  3. ax.set_title / axes[i].set_title  first subplot title (fallback)
  4. nearest preceding markdown header (last fallback)

When the same label repeats across cells, an --auto-disambiguate pass
prefixes a model-name token derived from preceding "Model Building —
<NAME>" / "## <NAME>" markdown headers so paired training-curve and
confusion-matrix charts get distinct filenames.

Output:
  <charts_dir>/NN_<slug>.png        sequential index, slugified label
  <charts_dir>/_manifest.tsv        index | filename | source-cell | label-source

Idempotent: re-running overwrites existing files; manifest is rewritten
each run.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


# Match str / f-str / r-str / b-str literals: optional prefix then quote.
_STR_PREFIX = r"(?:[fFrRbBuU]{0,2})"
TITLE_PATTERNS = [
    ("suptitle", re.compile(r"\.suptitle\(\s*" + _STR_PREFIX + r"['\"]([^'\"]+)['\"]")),
    ("title", re.compile(r"plt\.title\(\s*" + _STR_PREFIX + r"['\"]([^'\"]+)['\"]")),
    ("set_title", re.compile(r"\.set_title\(\s*" + _STR_PREFIX + r"['\"]([^'\"]+)['\"]")),
]

# Strip f-string interpolation placeholders before slugifying.
F_STRING_PLACEHOLDER = re.compile(r"\{[^}]*\}")

# Segment boundaries — anything that causes Jupyter to emit a figure.
SHOW_BOUNDARY = re.compile(r"plt\.show\s*\(\s*\)|fig\.show\s*\(\s*\)")

MODEL_HEADER = re.compile(
    r"^#+\s*(?:Model\s*Building\s*[-—:]\s*)?([A-Za-z0-9 +/\-]+?)\s*$"
)


@dataclass
class ChartRecord:
    index: int
    filename: str
    source_cell: int
    label: str
    label_source: str
    png_bytes: bytes


def slugify(text: str, max_len: int = 60) -> str:
    text = F_STRING_PLACEHOLDER.sub("", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower()
    return text[:max_len] or "untitled"


def cell_text(cell: dict) -> str:
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def first_header(md_text: str) -> str | None:
    for line in md_text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            return line.lstrip("# ").strip()
    return None


def extract_title_from_code(code: str) -> tuple[str, str] | None:
    """Find the most specific chart title in a code segment.

    Returns (title, source_kind) or None.
    """
    for kind, pattern in TITLE_PATTERNS:
        m = pattern.search(code)
        if m:
            return m.group(1), kind
    return None


def split_into_figure_segments(code: str, expected_outputs: int) -> list[str]:
    """Split a code cell into segments that each correspond to one figure
    output. Boundaries are plt.show() / fig.show() calls.

    If a cell has trailing prose / print statements after the last plt.show(),
    those segments are dropped so the segment count matches the output count.

    If the count still doesn't match (e.g. the cell calls a function that
    plots internally, or seaborn auto-displays), returns [full_code] so the
    caller falls back to the unified-title heuristic.
    """
    parts = SHOW_BOUNDARY.split(code)
    # Drop trailing segments with no title commands — these are usually
    # print statements / followup analysis after the last figure.
    while len(parts) > expected_outputs and parts:
        last = parts[-1]
        if any(p.search(last) for _, p in TITLE_PATTERNS):
            break
        parts = parts[:-1]
    if len(parts) == expected_outputs:
        return parts
    return [code]


def collect_model_context(history: list[str]) -> str | None:
    """Walk backwards through preceding markdown headers and return the
    first model-name-looking token (e.g. 'Simple ANN', 'VGG-16 + FF').
    """
    for header in reversed(history):
        match = MODEL_HEADER.match(header)
        if not match:
            continue
        name = match.group(1).strip()
        # Filter out generic structural headers
        if any(
            keyword in name.lower()
            for keyword in [
                "ann", "vgg", "cnn", "model", "transformer", "resnet",
                "efficientnet", "convnext", "winner",
            ]
        ):
            return name
    return None


def extract(nb_path: Path) -> list[ChartRecord]:
    nb = json.loads(nb_path.read_text())
    cells = nb.get("cells", [])

    header_history: list[str] = []
    records: list[ChartRecord] = []
    chart_idx = 0

    for cell_i, cell in enumerate(cells):
        if cell["cell_type"] == "markdown":
            h = first_header(cell_text(cell))
            if h:
                header_history.append(h)
            continue

        if cell["cell_type"] != "code":
            continue

        code = cell_text(cell)
        png_outputs = [o for o in cell.get("outputs", []) if "image/png" in o.get("data", {})]
        segments = split_into_figure_segments(code, len(png_outputs))
        fallback_title = extract_title_from_code(code)
        model_ctx = collect_model_context(header_history)

        for i, output in enumerate(png_outputs):
            png = output["data"]["image/png"]
            chart_idx += 1
            seg = segments[i] if len(segments) == len(png_outputs) else code
            seg_title = extract_title_from_code(seg) if seg is not code else None

            if seg_title:
                label, source_kind = seg_title
            elif fallback_title:
                label, source_kind = fallback_title
            elif header_history:
                label, source_kind = header_history[-1], "markdown_header"
            else:
                label, source_kind = f"cell{cell_i}", "fallback"

            # Prepend model context only if the label looks generic
            if (
                model_ctx
                and source_kind == "markdown_header"
                and model_ctx.lower() not in label.lower()
            ):
                label = f"{model_ctx} - {label}"
                source_kind += "+model_ctx"

            records.append(
                ChartRecord(
                    index=chart_idx,
                    filename="",  # filled in disambiguation pass
                    source_cell=cell_i,
                    label=label,
                    label_source=source_kind,
                    png_bytes=base64.b64decode(png),
                )
            )

    # ── Disambiguation pass: if multiple records share a slug, append _1, _2 ──
    slug_counts: Counter[str] = Counter()
    for r in records:
        slug_counts[slugify(r.label)] += 1

    seen: Counter[str] = Counter()
    for r in records:
        slug = slugify(r.label)
        if slug_counts[slug] > 1:
            seen[slug] += 1
            slug = f"{slug}_{seen[slug]}"
        r.filename = f"{r.index:02d}_{slug}.png"

    return records


def write_records(records: list[ChartRecord], out_dir: Path, dry_run: bool) -> None:
    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    manifest_lines = ["index\tfilename\tsource_cell\tlabel_source\tlabel"]
    for r in records:
        manifest_lines.append(
            f"{r.index:02d}\t{r.filename}\t{r.source_cell}\t{r.label_source}\t{r.label}"
        )
        if not dry_run:
            (out_dir / r.filename).write_bytes(r.png_bytes)

    if not dry_run:
        (out_dir / "_manifest.tsv").write_text("\n".join(manifest_lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("notebook", type=Path, help="Path to .ipynb file")
    ap.add_argument(
        "out_dir",
        nargs="?",
        type=Path,
        default=None,
        help="Directory to write PNGs to (default: <notebook_dir>/charts)",
    )
    ap.add_argument(
        "--out",
        dest="out_dir_flag",
        type=Path,
        default=None,
        help="Alternative way to specify the output directory",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be written without touching the filesystem",
    )
    args = ap.parse_args()

    if not args.notebook.exists():
        print(f"error: notebook not found: {args.notebook}", file=sys.stderr)
        return 2

    out_dir = args.out_dir_flag or args.out_dir or (args.notebook.parent / "charts")

    records = extract(args.notebook)
    if not records:
        print(f"no image/png outputs found in {args.notebook}")
        return 0

    write_records(records, out_dir, dry_run=args.dry_run)

    verb = "would extract" if args.dry_run else "extracted"
    print(f"{verb} {len(records)} chart(s) -> {out_dir}")
    if args.dry_run:
        print()
        print("preview (first 10):")
        for r in records[:10]:
            print(f"  {r.index:02d}  {r.filename}  [{r.label_source}]  {r.label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
