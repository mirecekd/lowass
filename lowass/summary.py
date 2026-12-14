# lowass/summary.py
"""Meeting summary: pure text helpers + one agent call. The prompt lives in lowass.toml [prompts].summary."""
from __future__ import annotations

from typing import Any

MIN_LINES = 3  # fewer transcript lines + chat turns than this: no summary (an accidental Clear)
# Czech transcript = about 2 characters per token (measured on the proxy), the models take 1M tokens (a few ~920k) and 64k of
# that is reserved for the answer: 1.5M characters is ~750k tokens. Only a monster meeting is cut, at the FRONT (the end is newest).
MAX_CHARS = 1_500_000


def build_prompt(template: str, project_name: str, meeting_text: str) -> str:
    body = meeting_text if len(meeting_text) <= MAX_CHARS else "...[earlier part cut]\n" + meeting_text[-MAX_CHARS:]
    return f"{template}\n\nPROJECT: {project_name}\n\nMEETING:\n{body}"


def worth_summarising(lines: int) -> bool:
    return lines >= MIN_LINES


def summarise(agent: Any, template: str, project_name: str, meeting_text: str) -> str:
    """One stateless agent call (nothing remembered). Returns '' when there is nothing to summarise."""
    if not meeting_text.strip():
        return ""
    return agent.run(build_prompt(template, project_name, meeting_text), "", remember=False).strip()


TITLE_MAX = 80


def split_title(summary: str) -> tuple[str, str]:
    """(title, body) of a summary that begins with a `TITLE: ...` line (the prompt asks for it). No such line: ('', summary)."""
    text = summary.strip()
    first, _, rest = text.partition("\n")
    head, sep, value = first.strip().partition(":")
    if not sep or head.strip().upper() != "TITLE":
        return "", text
    return " ".join(value.split())[:TITLE_MAX].strip(), rest.strip()
