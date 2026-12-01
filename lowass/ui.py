# lowass/ui.py
"""Floating always-on-top chat window (tkinter). Thread-safe: other threads only use post()."""
from __future__ import annotations

import queue
import tkinter as tk
from collections.abc import Callable
from tkinter import scrolledtext

from . import __version__
from .facts_window import FactsWindow
from .popup import HintCard
from .popup_logic import Rect
from .tooltip import attach
from .transcript_window import TranscriptWindow
from .ui_callbacks import Callbacks
from .ui_icon import apply as apply_icon
from .ui_icon import set_app_id
from .ui_parts import BACKGROUND, ENTRY_BG, ENTRY_FG, PARTIAL_COLOR, SURFACE, TEXT_COLOR
from .ui_place import (
    check_placed,
    fit_full_height,
    main_geometry,
    side_slots,
    start_geometry,
    work_area,
)
from .ui_poll import make_handlers
from .ui_theme import switch_theme, toggle_theme
from .ui_toolbar import build_toolbar
from .ui_widgets import LOG_COLORS, ShortcutBar, append_log
from .verdict import compile_verdicts


class FloatingWindow:
    def __init__(self, cfg: dict, cb: Callbacks, auto: bool, models: list[str], model: str,
                 projects: dict[str, str] | None = None, project: str = "", *, languages: list[str] | None = None,
                 shortcuts: list[dict] | None = None, translate_on: bool = False, transcript_open: bool = True,
                 hint_ttl: float = 25.0, theme_mode: str = "night",
                 default_rule: tuple[str, str] = ("de-DE", "cs-CZ")):
        set_app_id()
        self.root = tk.Tk()
        apply_icon(self.root)
        self.q: queue.Queue[tuple[str, str]] = queue.Queue()
        self.cb = cb
        self.on_clear = cb.on_clear
        on_toggle_auto, on_model, on_project, on_shortcut, on_private = (
            cb.on_toggle_auto, cb.on_model, cb.on_project, cb.on_shortcut, cb.on_private)
        on_copy = cb.on_copy
        # set by bind(): the window is built before the code that does the work
        self.on_submit: Callable[[str], None] = lambda _t: None
        self.on_check: Callable[[], None] = lambda: None
        self.on_screen: Callable[[], None] = lambda: None
        self.verdict_pat, self.verdict_colors = compile_verdicts(
            cfg.get("verdict_red", []), cfg.get("verdict_blue", []), cfg.get("verdict_green", []),
            cfg.get("verdict_info", []), cfg.get("verdict_opinion", []))
        font = (cfg["font"], cfg["font_size"])
        r = self.root
        r.title(f"{cfg['title']} - {__version__}")
        r.attributes("-topmost", True)
        r.attributes("-alpha", cfg["alpha"])
        r.configure(bg=BACKGROUND)
        r.geometry(start_geometry(r, cfg))  # on [ui].monitor (default: the highest-numbered one)
        r.after(600, lambda: (fit_full_height(r, cfg), check_placed(r)))  # fit the real frame (height full), log the place

        tb = build_toolbar(
            r, font, auto=auto, models=models, model=model, projects=dict(projects or {}), project=project,
            languages=list(languages or []), on_clear=self._clear_all, on_screen=self._screen,
            on_auto=on_toggle_auto, on_model=on_model, on_private=on_private, on_transcript=self._transcript_toggled,
            on_facts=self._facts_toggled, on_project=lambda name: on_project(self._key_of(name)),
            on_language=cb.on_language, on_theme=lambda: toggle_theme(self))
        self.private, self.transcript_btn, self.facts_btn, self.theme_button = tb.private, tb.transcript, tb.facts, tb.theme
        self.auto_var, self.model_var, self.project_var = tb.auto_var, tb.model_var, tb.project_var
        self._project_keys = dict(projects or {})

        self.status = tk.Label(r, text="starting...", anchor="w", bg=BACKGROUND, fg=PARTIAL_COLOR, font=font)
        self.status.pack(fill="x", padx=6, pady=(4, 0))

        self.log = scrolledtext.ScrolledText(r, wrap="word", state="disabled", bg=SURFACE, fg=TEXT_COLOR,
                                             insertbackground=TEXT_COLOR, font=font, relief="flat")
        self.log.pack(fill="both", expand=True, padx=6, pady=6)
        for tag, color in LOG_COLORS.items():
            self.log.tag_configure(tag, foreground=color)

        bottom = tk.Frame(r, bg=BACKGROUND)
        bottom.pack(fill="x", padx=6, pady=(0, 4))
        clear_chat = tk.Button(bottom, text="Clear chat", command=self.clear, font=(cfg["font"], max(6, cfg["font_size"] - 1)),
                               padx=6, pady=1)
        clear_chat.pack(side="right", anchor="n", padx=(4, 0))
        attach(clear_chat, "Wipes the chat window only (e.g. the meeting summary after Close meeting). Nothing else is touched.")
        ShortcutBar(bottom, shortcuts or [], font, on_shortcut)
        self.entry = tk.Entry(r, bg=ENTRY_BG, fg=ENTRY_FG, insertbackground=ENTRY_FG, font=font, relief="flat")
        self.entry.pack(fill="x", padx=6, pady=(0, 6), ipady=4)
        self.entry.bind("<Return>", self._submit)
        self.card = HintCard(r, self._geometry, on_copy or self._copy, ttl_sec=hint_ttl,
                             on_inline=lambda t: self._append("auto", t), area=self._area)
        self.transcript = TranscriptWindow(r, lambda: side_slots(r)[0], font, lambda: self.transcript_btn.set(False),
                                           list(languages or []), cb.on_rule, cb.on_translate, translate_on)
        self.facts = FactsWindow(r, lambda: side_slots(r)[1], font, self.facts_btn.set)
        if transcript_open:
            self.transcript_btn.set(True)
            self.transcript.open()
        switch_theme(r, self.theme_button, theme_mode)  # built with the night colours
        r.after(100, self._poll)

    def _facts_toggled(self, on: bool) -> None:
        if on:
            self.facts.open()
        else:
            self.facts.close()

    def _transcript_toggled(self, on: bool) -> None:
        if on:
            self.transcript.open()
        else:
            self.transcript.close()

    def _geometry(self) -> Rect:
        """Where the main window is."""
        return main_geometry(self.root)

    def _area(self) -> Rect:
        """The work area of the monitor the main window is on (the card must stay on that monitor)."""
        return work_area(self.root)

    def _copy(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.post("status", "suggested answer copied")

    def bind(self, on_submit: Callable[[str], None], on_check: Callable[[], None],
             on_screen: Callable[[], None]) -> None:
        self.on_submit, self.on_check, self.on_screen = on_submit, on_check, on_screen

    def post(self, kind: str, text: str) -> None:
        """kind: you bot auto err status stats heard project raise screen unhide private translate caption* hint*"""
        self.q.put((kind, text))

    def _screen(self) -> None:
        """The Screen button: hide the window, then the app grabs the screen and posts 'unhide'."""
        self.root.withdraw()
        self.root.after(300, self.on_screen)

    def _submit(self, _event=None) -> None:
        text = self.entry.get().strip()
        if text:
            self.entry.delete(0, "end")
            self.on_submit(text)

    def _clear_all(self) -> None:
        """Clear button: wipe the window AND the LLM context."""
        self.clear()
        self.on_clear()

    def clear(self) -> None:
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def _key_of(self, name: str) -> str:
        return next((k for k, v in self._project_keys.items() if v == name), name)

    def _append(self, tag: str, text: str) -> None:
        append_log(self.log, tag, text, self.verdict_pat, self.verdict_colors)

    def _poll(self) -> None:
        handlers = make_handlers(self)
        try:
            while True:
                kind, text = self.q.get_nowait()
                handler = handlers.get(kind)
                if handler is not None:
                    handler(text)
                else:
                    self._append(kind, text)
        except queue.Empty:
            pass
        self.card.tick()
        self.root.after(100, self._poll)

    def run(self) -> None:
        self.root.mainloop()
