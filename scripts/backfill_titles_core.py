# scripts/backfill_titles_core.py
"""Pure helpers of scripts/backfill_titles.py: read the head of a stored LOWASS meeting memory, build the titled head, group
the records of one meeting. The head format is the one of lowass.memlink.remember_payload:
  LOWASS meeting <summary|facts> (<sid>) <title>
  <body>"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

HEAD = re.compile(r"^LOWASS meeting (summary|facts) \(([^()\s]+)\)(?: (.+))?$")
MAX_WORDS = 8
MAX_TITLE_CHARS = 100
MAX_SOURCE_CHARS = 12000  # the summary of a long meeting is ~6000 characters; more is never needed for a title
NO_CONTENT = "NONE"
PROMPT = ("Give a title of max 8 words for this meeting, in the language of the text, reply with the title only. "
          f"If the text says the meeting had no real work content (it did not take place, only greetings, nothing to "
          f"summarise), reply with exactly {NO_CONTENT}.")


@dataclass(frozen=True)
class Record:
    """One stored meeting memory, as far as the backfill needs it."""

    id: str
    label: str  # 'summary' or 'facts'
    sid: str
    title: str  # '' = not titled yet
    body: str  # everything after the head line, unchanged
    project: str
    type: str
    agent_id: str
    concepts: tuple[str, ...]


@dataclass
class Group:
    """All latest records of one meeting (one sid), possibly in more than one project."""

    sid: str
    records: list[Record] = field(default_factory=list)

    @property
    def existing_title(self) -> str:
        return next((r.title for r in self.records if r.title), "")

    @property
    def untitled(self) -> list[Record]:
        return [r for r in self.records if not r.title]

    def source_text(self) -> str:
        """The summary if there is one, else the facts; '' when both are blank."""
        for label in ("summary", "facts"):
            for r in self.records:
                if r.label == label and r.body.strip():
                    return r.body.strip()[:MAX_SOURCE_CHARS]
        return ""


def parse_head(content: str) -> tuple[str, str, str, str] | None:
    """-> (label, sid, title, body), or None when the text is not a LOWASS meeting memory. title is '' when there is none."""
    head, _, body = content.partition("\n")
    m = HEAD.match(head.rstrip())
    return (m.group(1), m.group(2), (m.group(3) or "").strip(), body) if m else None


def build_content(label: str, sid: str, title: str, body: str) -> str:
    """The stored text with the titled head; the body is kept exactly as it was."""
    return f"LOWASS meeting {label} ({sid})" + (f" {title}" if title else "") + f"\n{body}"


def _text(memory: dict, key: str) -> str:
    value = memory.get(key)
    return value if isinstance(value, str) else ""


def to_record(memory: dict) -> Record | None:
    """A memory dict of GET /agentmemory/memories -> Record; None for other memories and for superseded ones (isLatest false)."""
    content, concepts = memory.get("content"), memory.get("concepts")
    if not isinstance(content, str) or memory.get("isLatest") is False or not isinstance(memory.get("id"), str):
        return None
    parsed = parse_head(content)
    if parsed is None:
        return None
    label, sid, title, body = parsed
    return Record(memory["id"], label, sid, title, body, _text(memory, "project"), _text(memory, "type"), _text(memory, "agentId"),
                  tuple(c for c in concepts if isinstance(c, str)) if isinstance(concepts, list) else ())


def group_by_sid(memories: list[dict]) -> list[Group]:
    """One Group per sid, oldest meeting first."""
    groups: dict[str, Group] = {}
    for memory in memories:
        record = to_record(memory)
        if record is not None:
            groups.setdefault(record.sid, Group(record.sid)).records.append(record)
    return [groups[sid] for sid in sorted(groups)]


def clean_title(raw: str) -> str:
    """The model's answer -> a one-line title of at most 8 words; '' when it says there was no content (NONE) or is empty."""
    line = next((ln.strip() for ln in raw.splitlines() if ln.strip()), "")
    line = re.sub(r"^(title|název|nazev)\s*:\s*", "", line.strip(" *#\"'`\u201c\u201d\u201e"), flags=re.IGNORECASE)
    line = line.strip(" *#\"'`\u201c\u201d\u201e").rstrip(".")
    if line.upper() == NO_CONTENT:
        return ""
    return " ".join(line.split()[:MAX_WORDS])[:MAX_TITLE_CHARS].strip()


def propose(group: Group, ask: Callable[[str], str]) -> tuple[str, str]:
    """-> (title, why_not). A titled sibling record gives its title without an LLM call."""
    if not group.untitled:
        return "", "already titled"
    if group.existing_title:
        return group.existing_title, ""
    text = group.source_text()
    if not text:
        return "", "no text"
    title = clean_title(ask(text))
    return (title, "") if title else ("", "no real content")


def apply_record(rest: Any, record: Record, title: str) -> str:
    """Create the titled copy of one record, return a short status. Raises RestError."""
    old = rest.get(record.id)
    if old is None or old.get("content") != build_content(record.label, record.sid, "", record.body):
        return "SKIPPED: the old memory changed or vanished"
    payload = {"content": build_content(record.label, record.sid, title, record.body), "project": record.project,
               "type": record.type or "fact", "concepts": list(record.concepts),
               **({"agentId": record.agent_id} if record.agent_id else {})}
    new = rest.remember(payload)
    stored = rest.get(new["id"])
    if stored is None or stored.get("content") != payload["content"]:
        return f"NOT CONFIRMED: {new['id']} reads back different; the old memory was kept"
    if record.id in (new.get("supersedes") or []):
        return f"ok {new['id']} (old {record.id} superseded, kept as history)"
    if rest.forget(record.id):
        return f"ok {new['id']} (old {record.id} deleted)"
    return f"ok {new['id']} (the old {record.id} could NOT be deleted and is still there)"
