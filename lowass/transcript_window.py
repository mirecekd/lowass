# lowass/transcript_window.py
"""A second small window with the running transcript and the translations; opened by the Transcript button.
It also holds the Translate switch and (with [debug]) the stats rows and heard lines."""
from __future__ import annotations

import sys
import tkinter as tk
from collections.abc import Callable
from tkinter import scrolledtext, ttk

from .languages import DEFAULT, translate_from_choices, translate_to_choices
from .layout import COLUMN_W, geometry_string
from .popup import _disable_activation
from .popup_logic import Rect
from .tooltip import attach
from .transcript_logic import HEARD_ROWS, STATS_ROWS, DebugLines, TranscriptLines
from .ui_parts import (
    BACKGROUND,
    DEBUG_COLORS,
    FINAL_COLOR,
    PARTIAL_COLOR,
    TRANSLATION_COLOR,
    parse_caption,
    parse_translation,
    shown_line,
)


class TranscriptWindow:
    """Never takes the keyboard focus; the X only hides it (the Transcript button opens it again), translation goes on."""

    def __init__(self, root: tk.Tk, slot: Callable[[], Rect], font: tuple[str, int],
                 on_closed: Callable[[], None] = lambda: None, languages: list[str] | None = None,
                 on_rule: Callable[[str, str], None] = lambda _f, _t: None,
                 on_translate: Callable[[bool], None] = lambda _on: None, translate_on: bool = False):
        self._root, self._slot, self._font = root, slot, font
        self._on_closed = on_closed  # the user closed the window with the X: the Transcript button must go off
        self._on_translate = on_translate
        self._translate = tk.BooleanVar(master=root, value=translate_on)
        self._debug = DebugLines()
        self._debug_labels: list[tk.Label] = []
        self._languages, self._on_rule = list(languages or []), on_rule  # FROM / TO dropdowns (none without languages)
        self._from, self._to = tk.StringVar(master=root, value=DEFAULT), tk.StringVar(master=root, value=DEFAULT)
        self._lines = TranscriptLines()
        self._window: tk.Toplevel | None = None
        self._text: scrolledtext.ScrolledText | None = None

    def is_open(self) -> bool:
        return self._window is not None and self._window.state() != "withdrawn"

    def open(self) -> None:
        window = self._ensure()
        slot = self._slot()
        window.geometry(geometry_string(slot))
        window.deiconify()
        window.lift()
        self._render()
        self._render_debug()

    def close(self) -> None:
        if self._window is not None:
            self._window.withdraw()

    def _user_close(self) -> None:
        """The X: hide it AND tell the owner (the Transcript button turns off); translation goes on."""
        self.close()
        self._on_closed()

    def caption(self, text: str) -> None:
        speaker, state, line = parse_caption(text)
        if speaker:
            self._lines.update(speaker, state, line)
            self._render()

    def translation(self, text: str) -> None:
        speaker, line, source = parse_translation(text)
        if speaker:
            self._lines.translate(speaker, line, source)
            self._render()

    def clear(self) -> None:
        self._lines.clear()
        self._render()

    def set_translate(self, on: bool) -> None:
        """The app switched translation (hotkey, start): only the switch moves, on_translate is not called."""
        self._translate.set(on)

    def stats(self, text: str) -> None:
        self._debug.show_stats(text)
        self._render_debug()

    def heard(self, text: str) -> None:
        self._debug.add_heard(text)
        self._render_debug()

    def _ensure(self) -> tk.Toplevel:
        if self._window is not None:
            return self._window
        window = tk.Toplevel(self._root)
        window.title("LOWASS - transcript")
        window.attributes("-topmost", True)
        window.configure(bg=BACKGROUND)
        window.protocol("WM_DELETE_WINDOW", self._user_close)  # the X = hide + the Transcript button off
        self._rule_bar(window)
        self._debug_area(window)
        text = scrolledtext.ScrolledText(window, wrap="word", state="disabled", bg="#252526", fg=FINAL_COLOR,
                                         font=self._font, relief="flat", borderwidth=0, highlightthickness=0)
        text.pack(fill="both", expand=True, padx=4, pady=4)
        for tag, color in (("partial", PARTIAL_COLOR), ("final", FINAL_COLOR), ("translation", TRANSLATION_COLOR)):
            text.tag_configure(tag, foreground=color)
        self._window, self._text = window, text
        if sys.platform == "win32":
            _disable_activation(window)
        return window

    def _rule_bar(self, window: tk.Toplevel) -> None:
        """Translate switch, then FROM -> TO: what is translated. 'default' = the configured pair (de-DE to cs-CZ); FROM also
        offers 'any'."""
        bar = tk.Frame(window, bg=BACKGROUND)
        bar.pack(fill="x", padx=4, pady=(4, 0))
        switch = tk.Checkbutton(bar, text="Translate", variable=self._translate, bg=BACKGROUND, fg=TRANSLATION_COLOR,
                                selectcolor=BACKGROUND, activebackground=BACKGROUND, activeforeground=TRANSLATION_COLOR,
                                font=self._font, command=lambda: self._on_translate(self._translate.get()))
        switch.pack(side="left", padx=(0, 8))
        attach(switch, "Foreign speech is translated (blue lines under the sentence) while this is ticked; otherwise it is "
                       "only transcribed.")
        if not self._languages:
            return
        tk.Label(bar, text="FROM", bg=BACKGROUND, fg=FINAL_COLOR, font=self._font).pack(side="left")
        for var, values in ((self._from, translate_from_choices(self._languages, "x")), (self._to, translate_to_choices(self._languages))):
            box = ttk.Combobox(bar, textvariable=var, values=values, state="readonly", font=self._font, width=9)
            box.pack(side="left", padx=(4, 8))
            box.bind("<<ComboboxSelected>>", lambda _e: self._on_rule(self._from.get(), self._to.get()))
            if var is self._from:
                tk.Label(bar, text="TO", bg=BACKGROUND, fg=FINAL_COLOR, font=self._font).pack(side="left")

    def _debug_area(self, window: tk.Toplevel) -> None:
        """Bottom strip with the stats rows and the heard lines; a row is packed only while it has text."""
        frame = tk.Frame(window, bg=BACKGROUND)
        frame.pack(side="bottom", fill="x", padx=4)
        small = ("Consolas", max(8, self._font[1] - 1))
        self._debug_labels = [tk.Label(frame, anchor="w", justify="left", bg=BACKGROUND, wraplength=COLUMN_W - 20, font=small)
                              for _ in range(STATS_ROWS + HEARD_ROWS)]

    def _render_debug(self) -> None:
        rows = self._debug.rows()
        for label in self._debug_labels:
            label.pack_forget()  # packed again in order: the rows move when the stats row count changes
        for label, (level, line) in zip(self._debug_labels, rows, strict=False):
            label.configure(text=line, fg=DEBUG_COLORS.get(level, DEBUG_COLORS["dim"]))
            label.pack(fill="x")

    def _render(self) -> None:
        if self._text is None or not self.is_open():
            return
        text = self._text
        text.update_idletasks()  # else yview is stale
        first, last = text.yview()
        at_end = last >= 0.999  # scrolled up to read: keep that place
        text.configure(state="normal")
        text.delete("1.0", "end")
        for entry in self._lines.entries:
            text.insert("end", shown_line(entry.speaker, entry.text) + "\n", "final" if entry.final else "partial")
            if entry.translation:
                text.insert("end", f"-> {entry.translation}\n", "translation")
        text.configure(state="disabled")
        text.update_idletasks()  # lay the new text out first, else the end is only estimated
        text.yview_moveto(1.0 if at_end else first)  # delete + insert reset the view to the top
