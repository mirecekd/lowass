# lowass/ui_icon.py
"""The LOWASS icon for the window title bar and the taskbar (Windows). Elsewhere (the tests, Linux) it does nothing."""
from __future__ import annotations

import ctypes
import logging
import sys
import tkinter as tk

from .config import ROOT

log = logging.getLogger("lowass.icon")
ICON = ROOT / "assets" / "lowass.ico"
APP_ID = "mirecekd.lowass"


def set_app_id() -> None:
    """BEFORE the window exists: without its own id the taskbar groups the window under pythonw.exe and shows the Python icon."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)  # type: ignore[attr-defined]
        except OSError as exc:
            log.warning("taskbar id not set: %s", exc)


def apply(root: tk.Tk) -> None:
    """Title bar + taskbar icon of the main window and of every window opened later (default=)."""
    if sys.platform == "win32" and ICON.is_file():
        try:
            root.iconbitmap(default=str(ICON))
        except tk.TclError as exc:
            log.warning("window icon not set: %s", exc)
