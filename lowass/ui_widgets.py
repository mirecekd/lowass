# lowass/ui_widgets.py
"""Small tkinter widgets of the floating window (checked by import, ruff and pyright only: no display here)."""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont
from typing import Any

from .theme import NIGHT, shown
from .tooltip import attach
from .ui_parts import (
    BACKGROUND,
    FACTS_COLOR,
    ON_FILL,
    PRIVATE_COLOR,
    TRANSLATION_COLOR,
    flow_rows,
)
from .verdict import color_lines

LOG_COLORS = {"you": NIGHT["you"], "bot": NIGHT["text"], "auto": NIGHT["auto"], "err": NIGHT["err"], "red": NIGHT["red"],
              "blue": NIGHT["blue"], "green": NIGHT["green"], "info": NIGHT["violet"], "opinion": NIGHT["yellow"]}
LOG_PREFIX = {"you": "> ", "auto": "[auto] ", "err": "[!] "}


def append_log(log: tk.Text, tag: str, text: str, verdict_pat: Any, verdict_colors: dict[str, str]) -> None:
    """Adds one entry to the read-only answer log; answers get their verdict lines coloured (red / blue)."""
    prefix = LOG_PREFIX.get(tag, "")
    lines = color_lines(text, verdict_pat, verdict_colors, tag) if tag in ("bot", "auto") else [(text, tag)]
    log.configure(state="normal")
    for i, (line, line_tag) in enumerate(lines):
        log.insert("end", (prefix if i == 0 else "") + line + "\n", line_tag)
    log.insert("end", "\n")
    log.configure(state="disabled")
    log.see("end")


class ShortcutBar:
    """Narrow prompt buttons (font one point smaller, padx=2, pady=1) that wrap to new rows with the window width."""

    def __init__(self, parent: tk.Misc, shortcuts: list[dict], font: tuple[str, int],
                 on_shortcut: Callable[[str, str], None]):
        small = (font[0], max(6, font[1] - 1))
        self.frame = tk.Frame(parent, bg=BACKGROUND)
        self.labels = [str(s.get("label", "")) for s in shortcuts]
        prompts = [str(s.get("prompt", "")) for s in shortcuts]
        self.buttons = [tk.Button(self.frame, text=label, font=small, padx=2, pady=1,
                                  command=lambda p=prompt, n=label: on_shortcut(p, n))
                        for label, prompt in zip(self.labels, prompts, strict=True)]
        for button, s in zip(self.buttons, shortcuts, strict=True):
            attach(button, str(s.get("tip") or s.get("prompt") or ""))  # the yellow tooltip shows the whole prompt
        self.char_px = tkfont.Font(font=small).measure("0")
        self._width = 0
        self.frame.bind("<Configure>", self._layout)
        if shortcuts:
            self.frame.pack(side="left", fill="x", expand=True)

    def _layout(self, event: tk.Event) -> None:
        if event.width == self._width:
            return
        self._width = event.width
        for button in self.buttons:
            button.grid_forget()
        for r, row in enumerate(flow_rows(self.labels, event.width, self.char_px)):
            for c, i in enumerate(row):
                self.buttons[i].grid(row=r, column=c, padx=(0, 2), pady=(0, 2), sticky="w")


class ToggleButton:
    """Toolbar toggle: looks like its neighbours when OFF, coloured with white text when ON (Private red, Transcript blue)."""

    def __init__(self, parent: tk.Misc, text: str, font: tuple[str, int], color: str,
                 on_change: Callable[[bool], None], on: bool = False):
        self.on = False
        self.color, self.on_change = color, on_change
        self.button = tk.Button(parent, text=text, font=font, command=self._click)
        self.button.pack(side="left", padx=(4, 0))
        keys = ("bg", "fg", "activebackground", "activeforeground")
        self._default = {k: str(self.button.cget(k)) for k in keys}
        if on:
            self.set(True)

    def set(self, on: bool) -> None:
        self.on = on
        color = shown(self.color)  # the colour in the current day/night mode
        lit = {"bg": color, "fg": ON_FILL, "activebackground": color, "activeforeground": ON_FILL}
        self.button.configure(**(lit if on else self._default))

    def _click(self) -> None:
        self.set(not self.on)
        self.on_change(self.on)


def private_button(parent: tk.Misc, font: tuple[str, int], on_private: Callable[[bool], None]) -> ToggleButton:
    """Red while on: nothing is captured or sent. It is also the Play/Pause button when `[private].start_on` is true."""
    toggle = ToggleButton(parent, "Private", font, PRIVATE_COLOR, on_private)
    attach(toggle.button, "Red = paused: nothing is listened to, transcribed, sent or stored. Click (or Ctrl+Alt+P) to switch.")
    return toggle


def transcript_button(parent: tk.Misc, font: tuple[str, int], on_transcript: Callable[[bool], None]) -> ToggleButton:
    """Blue while the transcript window is open; the X of that window turns it off."""
    toggle = ToggleButton(parent, "Transcript", font, TRANSLATION_COLOR, on_transcript)
    attach(toggle.button, "Blue = the transcript window is open (both sides, translations, the Translate switch). Click to "
                          "show or hide it; the X of the window hides it too.")
    return toggle


def facts_button(parent: tk.Misc, font: tuple[str, int], on_facts: Callable[[bool], None]) -> ToggleButton:
    """Copper while the facts window is open; the window also opens by itself with the first sheet of a meeting."""
    return ToggleButton(parent, "Facts", font, FACTS_COLOR, on_facts)
