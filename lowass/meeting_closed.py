# lowass/meeting_closed.py
"""What is left of a meeting when it is closed (Closed) and how its text is read back from the local files."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Closed:
    sid: str
    project: str
    path: Path
    lines: int  # transcript lines + agent turns: an (almost) empty meeting gets no summary
    pending: str  # transcript lines not stored in the vector store yet
    title: str = ""  # the Teams title of the meeting ('' when unknown)


def meeting_text(path: Path) -> str:
    """Transcript + agent chat of a meeting, read from the local files (works even if embedding never worked)."""
    parts = []
    for name, title in (("transcript.md", "TRANSCRIPT"), ("chat.md", "ASSISTANT CHAT")):
        f = path / name
        if f.exists():
            parts.append(f"{title}:\n{f.read_text(encoding='utf-8')}")
    return "\n".join(parts)
