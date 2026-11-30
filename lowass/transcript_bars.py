# lowass/transcript_bars.py
"""The two strips of the transcript window: the Translate switch with the FROM / TO dropdowns on top, the stats and heard
rows at the bottom. Built with the night colours (the window is recoloured afterwards)."""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from .languages import translate_from_choices, translate_to_choices
from .layout import COLUMN_W
from .tooltip import attach
from .transcript_logic import HEARD_ROWS, STATS_ROWS
from .ui_parts import BACKGROUND, FINAL_COLOR, TRANSLATION_COLOR


def rule_bar(window: tk.Toplevel, font: tuple[str, int], translate: tk.BooleanVar, languages: list[str],
             from_var: tk.StringVar, to_var: tk.StringVar, on_translate: Callable[[bool], None],
             on_rule: Callable[[str, str], None]) -> None:
    """Translate switch, then FROM -> TO: what is translated. 'default' = the configured pair (de-DE to cs-CZ); FROM also
    offers 'any'."""
    bar = tk.Frame(window, bg=BACKGROUND)
    bar.pack(fill="x", padx=4, pady=(4, 0))
    switch = tk.Checkbutton(bar, text="Translate", variable=translate, bg=BACKGROUND, fg=TRANSLATION_COLOR,
                            selectcolor=BACKGROUND, activebackground=BACKGROUND, activeforeground=TRANSLATION_COLOR,
                            font=font, command=lambda: on_translate(translate.get()))
    switch.pack(side="left", padx=(0, 8))
    attach(switch, "Foreign speech is translated (blue lines under the sentence) while this is ticked; otherwise it is "
                   "only transcribed.")
    if not languages:
        return
    tk.Label(bar, text="FROM", bg=BACKGROUND, fg=FINAL_COLOR, font=font).pack(side="left")
    for var, values in ((from_var, translate_from_choices(languages, "x")), (to_var, translate_to_choices(languages))):
        box = ttk.Combobox(bar, textvariable=var, values=values, state="readonly", font=font, width=9)
        box.pack(side="left", padx=(4, 8))
        box.bind("<<ComboboxSelected>>", lambda _e: on_rule(from_var.get(), to_var.get()))
        if var is from_var:
            tk.Label(bar, text="TO", bg=BACKGROUND, fg=FINAL_COLOR, font=font).pack(side="left")


def debug_area(window: tk.Toplevel, font: tuple[str, int]) -> list[tk.Label]:
    """Bottom strip with the stats rows and the heard lines; a row is packed only while it has text."""
    frame = tk.Frame(window, bg=BACKGROUND)
    frame.pack(side="bottom", fill="x", padx=4)
    small = ("Consolas", max(8, font[1] - 1))
    return [tk.Label(frame, anchor="w", justify="left", bg=BACKGROUND, wraplength=COLUMN_W - 20, font=small)
            for _ in range(STATS_ROWS + HEARD_ROWS)]
