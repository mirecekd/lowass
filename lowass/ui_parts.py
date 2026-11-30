# lowass/ui_parts.py
"""Pure helpers of the floating window (no tkinter, tested offline): button wrapping, caption state and parsing."""
from __future__ import annotations

from .theme import NIGHT, shown

# The widgets are built with the NIGHT palette; a day window is that tree recoloured (see theme.py and ui_theme.py).
PARTIAL_COLOR, FINAL_COLOR, TRANSLATION_COLOR = NIGHT["muted"], NIGHT["final"], NIGHT["blue"]
PRIVATE_COLOR, BACKGROUND, SURFACE = NIGHT["private"], NIGHT["bg"], NIGHT["surface"]
TEXT_COLOR, ENTRY_BG, ENTRY_FG, ON_FILL = NIGHT["text"], NIGHT["entry_bg"], NIGHT["entry_fg"], NIGHT["on_fill"]
FACTS_COLOR = NIGHT["facts"]  # copper, like the headings of the facts window
HEADING_COLOR = NIGHT["heading"]
DEBUG_COLORS = {k: NIGHT[k] for k in ("hot", "ok", "dim", "err", "heard")}  # debug rows


def debug_color(level: str) -> str:
    """The colour of a debug row in the current day/night mode."""
    return shown(DEBUG_COLORS.get(level, DEBUG_COLORS["dim"]))


NAMED = "\x1e"  # first character of a caption text that already starts with a Teams speaker name: no "Protistrana: " label


def shown_line(speaker: str, text: str) -> str:
    """The line as shown in the windows: `speaker: text`, or just `Name: text` when Voice put a Teams name in front."""
    return text[len(NAMED):] if text.startswith(NAMED) else f"{speaker}: {text}"


def flow_rows(labels: list[str], width_px: int, char_px: int, pad_px: int = 2) -> list[list[int]]:
    """Label indices per row; a new row starts when the next button would not fit. A too wide label gets its own row."""
    rows: list[list[int]] = []
    used = 0
    for i, label in enumerate(labels):
        need = len(label) * char_px + 2 * pad_px + 2 * 2 + 2  # text + padding + border + gap
        if not rows or used + need > width_px:
            rows.append([])
            used = 0
        rows[-1].append(i)
        used += need
    return rows


def parse_caption(text: str) -> tuple[str, str, str]:
    """'Speaker<TAB>partial|final<TAB>text' -> (speaker, state, text); malformed input gives empty strings."""
    parts = text.split("\t", 2)
    if len(parts) != 3 or not parts[0] or parts[1] not in ("partial", "final"):
        return "", "", ""
    return parts[0], parts[1], parts[2]


def parse_translation(text: str) -> tuple[str, str, str]:
    """'Speaker<TAB>translation<TAB>source sentence' -> (speaker, translation, source). The source says which sentence the
    translation belongs to (it arrives about a second later, when the next sentence may already be on screen); it is
    empty in the old two-field form. Malformed input gives empty strings."""
    parts = text.split("\t", 2)
    if len(parts) < 2 or not parts[0]:
        return "", "", ""
    return parts[0], parts[1], parts[2] if len(parts) == 3 else ""


def pick_line(lines: list, speaker: str, source: str, fallback: object) -> object:
    """The newest finished line of `speaker` whose text is `source` and that has no translation yet; `fallback` when the
    source is unknown (old form) or no such line is left."""
    if source:
        for line in reversed(lines):
            if _get(line, "speaker") == speaker and _get(line, "text") == source and not _get(line, "translation") \
                    and _get(line, "final", _get(line, "state") == "final"):
                return line
    return fallback


def _get(line: object, key: str, default: object = "") -> object:
    return line.get(key, default) if isinstance(line, dict) else getattr(line, key, default)
