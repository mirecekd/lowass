# lowass/ui_poll.py
"""What the floating window does with each message that other threads post() to it (kind -> handler)."""
from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox
from typing import Any

from .project_picker import ProjectPicker


def make_handlers(win: Any) -> dict[str, Callable[[str], None]]:
    """Message kind -> action on the window `win` (a FloatingWindow). Any other kind is a line of the answer log."""

    def hint(text: str) -> None:  # 'who<TAB>waited seconds<TAB>text'
        who, _, rest = text.partition("\t")
        waited, _, body = rest.partition("\t")
        win.card.show(who, float(waited) if waited.replace(".", "", 1).isdigit() else 0.0, body)

    def raise_window(_text: str) -> None:
        win.root.deiconify()
        win.root.lift()
        win.entry.focus_force()

    def offer_close(_text: str) -> None:  # the call ended: close the meeting? (one question at a time; the flag lives on the window)
        if getattr(win, "offer_open", False):
            return
        win.offer_open = True
        try:
            win.root.deiconify()
            win.root.lift()
            if messagebox.askyesno("LOWASS", "The call ended. Close the meeting and write the summary?", parent=win.root):
                win.cb.on_clear()
        finally:
            win.offer_open = False

    def status(text: str) -> None:
        win.status.configure(text=text[:70])  # configure() returns the options: discarded here


    def translate(text: str) -> None:  # from the app: the switch in the transcript window moves, no on_translate call
        win.transcript.set_translate(text == "1")

    def facts_reset(_text: str) -> None:
        win.facts.reset()

    def ask_project(current: str) -> None:  # a new meeting begins: which project is it?
        if getattr(win, "picker", None) is None:  # make_handlers is rebuilt on every poll: the picker lives on the window
            win.picker = ProjectPicker(win.root)
        win.picker.ask(win._project_keys, current, win.cb.on_project_chosen, win.cb.on_project_cancelled)

    return {
        "facts": win.facts.show_sheet,
        "facts_reset": facts_reset,
        "status": status,
        "stats": win.transcript.stats,
        "heard": win.transcript.heard,
        "private": lambda t: win.private.set(t == "1"),      # from a hotkey: no on_private call
        "translate": translate,
        "caption": win.transcript.caption,  # the transcript window gets every caption, open or not
        "caption_tr": win.transcript.translation,
        "caption_clear": lambda _t: win.transcript.clear(),
        "hint": hint,
        "hint_clear": lambda _t: win.card.hide(),
        "hint_copy": lambda _t: win.card.copy(),  # the hotkey: copy what the visible card says
        "ask_project": ask_project,
        "project": lambda t: win.project_var.set(win._project_keys.get(t, t)),  # a failed switch resets the dropdown
        "screen": lambda _t: win._screen(),
        "unhide": lambda _t: win.root.deiconify(),
        "raise": raise_window,
        "offer_close": offer_close,
    }
