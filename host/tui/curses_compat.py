"""Single import boundary for the curses TUI on supported Python platforms."""
from __future__ import annotations

import sys

try:
    import curses as curses
except ImportError as exc:  # Windows provides this module via windows-curses.
    if sys.platform == "win32":
        raise RuntimeError("TUI curses ausente. Execute install.ps1 para instalar windows-curses.") from exc
    raise

# PDCurses builds may omit ncurses' default-color extension; colors still work
# with the terminal's default background value used by this UI.
if not hasattr(curses, "use_default_colors"):
    curses.use_default_colors = lambda: 0


def run(callback):
    """Keep the curses entry-point behind one compatibility boundary."""
    return curses.wrapper(callback)
