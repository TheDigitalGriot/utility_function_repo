#!/usr/bin/env python3
"""
Notebook Builder — Reliable .ipynb cell editing via direct JSON manipulation.

WHY THIS EXISTS:
The NotebookEdit tool's `cell_id` parameter expects actual cell metadata IDs,
but JHU assignment notebooks typically have NO cell IDs (they show as "NO_ID").
The display labels from the Read tool (e.g., "cell-0", "cell-22") are rendering
artifacts, not real IDs. Using them with NotebookEdit causes edits to land in
wrong positions, code to be injected into markdown cells, and sections to become
jumbled. This script bypasses that entirely by editing the .ipynb JSON directly
using 0-based cell indices.

USAGE PATTERN:
  1. Copy the assignment template to the solution directory
  2. Create a project-specific build script that imports this module
  3. Use set_source() to fill empty cells and insert_md_after() for observations
  4. Run the build script to produce the complete notebook
  5. Open in JupyterLab, Kernel -> Restart & Run All

EXAMPLE (project-specific build script):
    from notebook_builder import NotebookBuilder

    nb = NotebookBuilder("My_Solution_Notebook.ipynb")

    # Fill an empty code cell at index 22
    nb.set_source(22, '''
    # ── Display image counts ──
    for cls in classes:
        print(f"{cls}: {len(os.listdir(os.path.join(path, cls)))}")
    ''')

    # Insert an observation markdown cell after the chart
    nb.insert_md_after(22, '''**Observations:**
    - **Finding 1** — detail with specific values.
    - **Finding 2** — business implication.''')

    # IMPORTANT: After insert_md_after(), all subsequent indices shift by 1.
    # The offset is tracked automatically via nb.offset.
    # Use (original_index + nb.offset) for all subsequent cells.

    nb.set_source(24 + nb.offset, '''# next code cell...''')

    nb.save()

CELL SOURCE FORMAT:
  The .ipynb `source` field is an array of strings, each ending with '\\n'
  (except the last line). This module handles the conversion automatically —
  just pass a normal Python string to set_source().
"""
import json
import sys


class NotebookBuilder:
    """Manipulate Jupyter notebook cells by index, tracking insertion offsets."""

    def __init__(self, notebook_path):
        self.path = notebook_path
        with open(notebook_path) as f:
            self.nb = json.load(f)
        self.cells = self.nb["cells"]
        self.offset = 0  # Cumulative shift from inserted cells
        self._original_count = len(self.cells)

    def set_source(self, idx, source_str):
        """Replace the source content of cell at absolute index `idx`.

        Args:
            idx: 0-based cell index (account for offset if cells were inserted).
            source_str: Python string with the new cell content.
                        Leading/trailing blank lines are stripped.
        """
        if idx < 0 or idx >= len(self.cells):
            raise IndexError(
                f"Cell index {idx} out of range (notebook has {len(self.cells)} cells)"
            )
        # Strip leading blank line that triple-quoted strings often produce
        source_str = source_str.strip("\n")
        lines = source_str.split("\n")
        # .ipynb format: each line except last needs trailing \n
        formatted = []
        for i, line in enumerate(lines):
            if i < len(lines) - 1:
                formatted.append(line + "\n")
            else:
                formatted.append(line)
        self.cells[idx]["source"] = formatted

    def insert_md_after(self, idx, source_str):
        """Insert a new markdown cell AFTER the cell at absolute index `idx`.

        Increments self.offset by 1 so subsequent original indices can be
        adjusted with (original_idx + self.offset).

        Args:
            idx: 0-based index of the cell AFTER which to insert.
            source_str: Markdown content for the new cell.

        Returns:
            The index of the newly inserted cell.
        """
        new_cell = {
            "cell_type": "markdown",
            "metadata": {},
            "source": [],
        }
        self.cells.insert(idx + 1, new_cell)
        self.set_source(idx + 1, source_str)
        self.offset += 1
        return idx + 1

    def insert_code_after(self, idx, source_str):
        """Insert a new code cell AFTER the cell at absolute index `idx`.

        Same offset tracking as insert_md_after().

        Args:
            idx: 0-based index of the cell AFTER which to insert.
            source_str: Code content for the new cell.

        Returns:
            The index of the newly inserted cell.
        """
        new_cell = {
            "cell_type": "code",
            "metadata": {},
            "source": [],
            "outputs": [],
            "execution_count": None,
        }
        self.cells.insert(idx + 1, new_cell)
        self.set_source(idx + 1, source_str)
        self.offset += 1
        return idx + 1

    def get_cell_preview(self, idx, max_chars=80):
        """Return a short preview of cell content at index `idx`."""
        src = "".join(self.cells[idx].get("source", []))
        preview = src.strip()[:max_chars].replace("\n", " | ")
        return f"[{self.cells[idx]['cell_type']:8s}] {preview}"

    def dump_structure(self):
        """Print the full notebook structure with index, type, and preview."""
        for i, cell in enumerate(self.cells):
            src = "".join(cell.get("source", []))
            first_line = src.strip()[:90].replace("\n", " | ")
            ct = cell["cell_type"]
            marker = "  " if ct == "code" else "MD"
            print(f"{i:3d} [{marker}] {first_line}")

    def verify(self):
        """Run basic integrity checks and report issues."""
        issues = []
        for i, cell in enumerate(self.cells):
            src = "".join(cell.get("source", []))
            ct = cell["cell_type"]

            # Check for empty code cells (common sign of unfilled stubs)
            if ct == "code" and src.strip() == "":
                issues.append(f"  Cell {i}: EMPTY code cell (unfilled stub?)")

            # Check for code in markdown cells (common NotebookEdit bug)
            if ct == "markdown" and src.strip().startswith(("import ", "from ", "def ", "class ")):
                issues.append(f"  Cell {i}: Markdown cell looks like it contains code")

        total = len(self.cells)
        inserted = total - self._original_count
        print(f"Total cells: {total} (original: {self._original_count}, inserted: {inserted})")
        print(f"Offset: {self.offset}")

        if issues:
            print(f"\nISSUES FOUND ({len(issues)}):")
            for issue in issues:
                print(issue)
        else:
            print("No issues found.")

        return len(issues) == 0

    def save(self, output_path=None):
        """Save the notebook to disk.

        Args:
            output_path: Path to write to. Defaults to the original path (overwrite).
        """
        out = output_path or self.path
        self.nb["cells"] = self.cells
        with open(out, "w") as f:
            json.dump(self.nb, f, indent=1)

        total = len(self.cells)
        inserted = total - self._original_count
        print(
            f"Saved: {out} — {total} cells "
            f"(original {self._original_count} + {inserted} inserted)"
        )


# ── CLI: verify or dump a notebook ──
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python notebook_builder.py <notebook.ipynb> [dump|verify]")
        sys.exit(1)

    path = sys.argv[1]
    action = sys.argv[2] if len(sys.argv) > 2 else "verify"

    nb = NotebookBuilder(path)
    if action == "dump":
        nb.dump_structure()
    elif action == "verify":
        nb.verify()
    else:
        print(f"Unknown action: {action}. Use 'dump' or 'verify'.")
