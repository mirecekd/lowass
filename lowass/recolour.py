# lowass/recolour.py
"""Switches a built widget tree between the night and day palettes by colour VALUE (night hex -> day hex and back).
Duck-typed on the tk methods (cget, configure, winfo_children, tag_names, find_all), so tests use a fake tree."""
from __future__ import annotations

from tkinter import TclError
from typing import Any

from . import theme

OPTIONS = ("background", "foreground", "selectcolor", "activebackground", "activeforeground", "insertbackground",
           "highlightbackground", "highlightcolor", "disabledforeground", "troughcolor")


def _mapped(table: dict[str, str], value: Any) -> str | None:
    """The new colour for `value`, None when it is not a palette colour (system colours, names) or does not change."""
    new = table.get(str(value).lower())
    return new if new is not None and new != str(value).lower() else None


def _walk(widget: Any, table: dict[str, str]) -> None:
    for option in OPTIONS:
        try:
            new = _mapped(table, widget.cget(option))
        except TclError:  # this widget has no such option
            new = None
        if new:
            widget.configure(**{option: new})
    if hasattr(widget, "tag_names"):  # Text, ScrolledText: tags carry the colours of the lines
        for tag in widget.tag_names():
            for option in ("foreground", "background"):
                new = _mapped(table, widget.tag_cget(tag, option))
                if new:
                    widget.tag_configure(tag, **{option: new})
    if hasattr(widget, "find_all"):  # Canvas: the countdown bar of the hint card
        for item in widget.find_all():
            for option in ("fill", "outline"):
                new = _mapped(table, widget.itemcget(item, option))
                if new:
                    widget.itemconfigure(item, **{option: new})
    for child in widget.winfo_children():  # includes every Toplevel of the application
        _walk(child, table)


def recolour(widget: Any, old_mode: str, new_mode: str) -> None:
    """Every colour of `widget` and all its descendants that is a colour of the `old_mode` palette becomes the colour of
    the same role in `new_mode`. Other colours stay."""
    if old_mode != new_mode:
        _walk(widget, theme.value_map(old_mode, new_mode))


def themed(window: Any) -> None:
    """For a window that was just built with the night colours: gives it the colours of the current mode."""
    recolour(window, "night", theme.mode())


TTK_OPTIONS = {"fieldbackground": "surface", "foreground": "text", "background": "bg", "arrowcolor": "text",
               "selectbackground": "heading"}
TTK_MAPPED = ("fieldbackground", "foreground")  # the readonly dropdown colours come from the style MAP, not the plain value
TTK_STYLES = ("TCombobox", "TScrollbar")


def apply_ttk(style: Any, new_mode: str, original: dict[str, tuple[dict[str, str], dict[str, Any]]]) -> None:
    """The ttk widgets (the dropdowns) do not follow the tk options: day sets the palette on the style. Night puts back what
    the theme had (values and state maps, remembered in `original` when the style is first changed to day); before that
    night is the theme's own look and nothing is touched."""
    for name in TTK_STYLES:
        if new_mode != "day" and name not in original:
            continue
        if name not in original:
            original[name] = ({o: str(style.lookup(name, o) or "") for o in TTK_OPTIONS},
                              {o: style.map(name, o) for o in TTK_MAPPED})
        plain, mapped = original[name]
        if new_mode == "day":
            plain = {o: theme.PALETTES["day"][role] for o, role in TTK_OPTIONS.items()}
            mapped = {o: [("readonly", plain[o])] for o in TTK_MAPPED}
        style.configure(name, **{o: v for o, v in plain.items() if v})
        style.map(name, **mapped)
