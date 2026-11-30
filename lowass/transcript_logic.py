# lowass/transcript_logic.py
"""Pure logic of the transcript window: lines per speaker and the translation hanging under the final line."""
from __future__ import annotations

from dataclasses import dataclass, field

from .debug import parse_rows
from .ui_parts import pick_line

STATS_ROWS, HEARD_ROWS = 5, 2  # the most rows the debug area of the transcript window shows
HEARD_CHARS = 50  # a heard line is cut to this: one row each, the strip must not grow and eat the transcript


@dataclass
class Entry:
    speaker: str
    text: str = ""
    final: bool = False
    translation: str = ""


@dataclass
class TranscriptLines:
    """One open (partial) entry per speaker, finished entries stay; the translation hangs under the last final one."""

    keep: int = 200
    entries: list[Entry] = field(default_factory=list)
    _open: dict[str, Entry] = field(default_factory=dict)
    _last_final: dict[str, Entry] = field(default_factory=dict)

    def update(self, speaker: str, state: str, text: str) -> None:
        if state not in ("partial", "final"):
            return
        entry = self._open.get(speaker)
        if entry is None:
            entry = Entry(speaker)
            self.entries.append(entry)
            self._open[speaker] = entry
        entry.text = text
        if state == "final":
            del self._open[speaker]
            entry.final = True
            if text.strip():
                self._last_final[speaker] = entry
            else:
                self.entries.remove(entry)
        del self.entries[:-self.keep]

    def translate(self, speaker: str, text: str, source: str = "") -> None:
        entry = pick_line(self.entries, speaker, source, self._last_final.get(speaker))
        if isinstance(entry, Entry):
            entry.translation = text

    def clear(self) -> None:
        self.entries.clear()
        self._open.clear()
        self._last_final.clear()


@dataclass
class DebugLines:
    """What the debug area of the transcript window shows: the stats rows (level, text), then the last heard lines.
    Both only arrive while `[debug]` is enabled; no rows = the area stays empty."""

    stats: list[tuple[str, str]] = field(default_factory=list)
    heard: list[str] = field(default_factory=list)

    def show_stats(self, text: str) -> None:
        self.stats = parse_rows(text)[:STATS_ROWS] if text.strip() else []

    def add_heard(self, text: str) -> None:
        self.heard.append(text if len(text) <= HEARD_CHARS else text[:HEARD_CHARS - 3] + "...")
        del self.heard[:-HEARD_ROWS]

    def rows(self) -> list[tuple[str, str]]:
        return [*self.stats, *(("heard", f"~ {line}") for line in self.heard)]
