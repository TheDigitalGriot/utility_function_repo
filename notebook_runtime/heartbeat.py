"""Heartbeat context manager + section banner for long-running notebook cells.

Pattern: wrap a long-running block (PDF parse, vector index build, RAGAS sweep)
in `with Heartbeat("label", interval=30):` and the notebook output will keep
printing elapsed time every N seconds — so the cell visibly proves it's alive
instead of looking hung.

The `banner()` helper just prints a separator-wrapped title so logs are
scannable when you scroll back through a long run.

Usage:
    from notebook_runtime.heartbeat import Heartbeat, banner

    banner("Stage 1 — PDF parse")
    with Heartbeat("Docling parse", interval=30):
        results = converter.convert_all(pdfs)

Origin: extracted from a JHU AI Project 4 RAG notebook where Docling parses
ran 45+ minutes cold and the kernel-busy spinner made it impossible to tell
whether the cell had hung.
"""

from __future__ import annotations

import threading
import time


class Heartbeat:
    """Background heartbeat that prints elapsed time every `interval` seconds.

    Use as a context manager around long-running operations so the notebook
    output proves the cell is still alive instead of looking hung.

    Parameters
    ----------
    label : str
        Human-readable name for the operation. Printed on enter, every
        heartbeat tick, and on exit.
    interval : int, default 30
        Seconds between heartbeat prints. 30s is a good default for
        multi-minute operations; drop to 5–10s for sub-minute ops.

    Example
    -------
    >>> with Heartbeat("PDF parse", interval=10):
    ...     time.sleep(25)
      [PDF parse] started — heartbeat every 10s
        [PDF parse] still running (0m10s elapsed)
        [PDF parse] still running (0m20s elapsed)
      [PDF parse] complete (0m25s total)
    """

    def __init__(self, label: str, interval: int = 30):
        self.label = label
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._t0: float | None = None

    def __enter__(self) -> "Heartbeat":
        self._t0 = time.time()
        print(f"  [{self.label}] started — heartbeat every {self.interval}s", flush=True)

        def _loop() -> None:
            while not self._stop.wait(self.interval):
                elapsed = int(time.time() - self._t0)
                m, s = divmod(elapsed, 60)
                print(f"    [{self.label}] still running ({m}m{s:02d}s elapsed)", flush=True)

        self._thread = threading.Thread(target=_loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> bool:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1)
        elapsed = int(time.time() - (self._t0 or time.time()))
        m, s = divmod(elapsed, 60)
        print(f"  [{self.label}] complete ({m}m{s:02d}s total)", flush=True)
        return False


def banner(title: str, char: str = "─", width: int = 72) -> None:
    """Print a section banner so logs are scannable when scrolled past.

    Parameters
    ----------
    title : str
        The text to display in the banner.
    char : str, default "─"
        Character used for the top/bottom rule.
    width : int, default 72
        Rule width in characters.
    """
    print(f"\n{char * width}\n  {title}\n{char * width}", flush=True)
