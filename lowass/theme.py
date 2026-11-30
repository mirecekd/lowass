# lowass/theme.py
"""Day and night colours of every window: two palettes (role -> hex) and the Windows setting. No tkinter here.
The code builds its widgets with the NIGHT values; a day window is that widget tree recoloured by VALUE (night hex -> day hex),
so a colour is only found in the table when it is a palette value, and two roles never share one hex in the same palette."""
from __future__ import annotations

import importlib

NIGHT = {
    "bg": "#1e1e1e", "surface": "#252526", "text": "#d4d4d4", "final": "#e6e6e6", "muted": "#8a8a8a",
    "blue": "#4fc1ff", "private": "#c0392b", "red": "#ff5c5c", "green": "#7ed07e", "violet": "#c586c0",
    "yellow": "#ffd75f", "you": "#9cdcfe", "auto": "#dcdcaa", "err": "#f48771",
    "hot": "#b5f2a0", "ok": "#6a9955", "dim": "#7a7a7a", "heard": "#808080",
    "heading": "#e7ac80", "facts": "#b87333", "entry_bg": "#3c3c3c", "entry_fg": "#fffffe", "on_fill": "#ffffff",
    "tip_bg": "#ffffe1", "tip_fg": "#000000",
}
# Copper light: paper background, dark text, copper accent. Two night roles never share one hex (entry_fg is #fffffe, one
# digit off the white of on_fill), so the value map is unambiguous in both directions.
DAY = {
    "bg": "#f6efe6", "surface": "#fffaf3", "text": "#2a2f2e", "final": "#252a29", "muted": "#6b6f6c",
    "blue": "#1f6fb0", "private": "#c0392b", "red": "#b3261e", "green": "#2e7d32", "violet": "#8a3f9b",
    "yellow": "#9a6a00", "you": "#0e7490", "auto": "#7a6f1c", "err": "#c2410c",
    "hot": "#3f7d20", "ok": "#4d7a3a", "dim": "#6f746f", "heard": "#686d69",
    "heading": "#9c5f2b", "facts": "#a35f2a", "entry_bg": "#fffefc", "entry_fg": "#2b302f", "on_fill": "#ffffff",
    "tip_bg": "#fff3dc", "tip_fg": "#1a1a1a",
}
PALETTES = {"night": NIGHT, "day": DAY}
MODES = tuple(PALETTES)
REGISTRY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

_mode = "night"


def value_map(old: str, new: str) -> dict[str, str]:
    """Every colour of the `old` palette -> the same role's colour in the `new` palette."""
    return {PALETTES[old][role]: PALETTES[new][role] for role in PALETTES[old]}


def mode() -> str:
    return _mode


def set_mode(new: str) -> None:
    global _mode
    _mode = new if new in PALETTES else "night"


def color(role: str) -> str:
    """The colour of `role` in the current mode."""
    return PALETTES[_mode][role]


def shown(night_hex: str) -> str:
    """A night colour as it looks in the current mode (colours not in the palette stay as they are)."""
    return value_map("night", _mode).get(night_hex.lower(), night_hex)


def start_mode(saved: object, configured: object = "auto") -> str:
    """The mode at start: the choice saved by the toolbar button, else `[ui].theme`, else ('auto') the Windows setting."""
    for choice in (saved, configured):
        if choice in PALETTES:
            return str(choice)
    return detect_windows_mode()


def detect_windows_mode() -> str:
    """'day' when Windows apps use the light theme (AppsUseLightTheme = 1); 'night' for 0 and for any error (no registry)."""
    try:
        winreg = importlib.import_module("winreg")  # Windows only; imported by name so other platforms type-check too
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
            value, _kind = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return "day" if value == 1 else "night"
    except Exception:  # noqa: BLE001 - no registry, no value, any error: night
        return "night"
