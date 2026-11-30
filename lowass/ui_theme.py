# lowass/ui_theme.py
"""The day/night switch of the floating window: recolours every window of the application at once."""
from __future__ import annotations

from tkinter import ttk
from typing import Any

from . import theme
from .recolour import apply_ttk, recolour

TOOLTIP = "Switches the windows between day and night colours. Starts with the Windows setting."
_ttk_original: dict[str, tuple[dict[str, str], dict[str, Any]]] = {}


def other(mode: str) -> str:
    return "night" if mode == "day" else "day"


def switch_label(mode: str) -> str:
    """The button names the mode it switches TO."""
    return "Night" if mode == "day" else "Day"


def switch_theme(root: Any, button: Any, mode: str) -> None:
    """Everything built so far (main window, transcript, facts, hint card, picker) gets the colours of `mode`; windows built
    later read the current mode themselves (recolour.themed)."""
    old = theme.mode()
    theme.set_mode(mode)
    recolour(root, old, theme.mode())
    apply_ttk(ttk.Style(root), theme.mode(), _ttk_original)
    button.configure(text=switch_label(theme.mode()))


def toggle_theme(window: Any) -> None:
    """The toolbar button: switch at once and report the choice (it is saved)."""
    new = other(theme.mode())
    switch_theme(window.root, window.theme_button, new)
    window.cb.on_theme(new)
