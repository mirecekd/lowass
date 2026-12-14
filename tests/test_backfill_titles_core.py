# tests/test_backfill_titles_core.py
"""scripts/backfill_titles_core: head parsing, grouping, title cleaning and the title proposal, with plain data."""
from __future__ import annotations

import pytest

from scripts.backfill_titles_core import (
    Group,
    build_content,
    clean_title,
    group_by_sid,
    parse_head,
    propose,
    to_record,
)

SID = "20261125-094628158"
OTHER = "20261126-100021485"


def mem(mid: str, label: str, sid: str, body: str = "BODY line", title: str = "", **extra) -> dict:
    head = f"LOWASS meeting {label} ({sid})" + (f" {title}" if title else "")
    return {"id": mid, "content": f"{head}\n{body}", "project": "ACME", "type": "fact", "agentId": "mirek", "isLatest": True,
            "concepts": ["lowass", f"lowass-{label}", f"lowass-meeting-{sid}"], **extra}


def test_parse_head_with_and_without_title() -> None:
    assert parse_head(f"LOWASS meeting summary ({SID})\nline 1\nline 2") == ("summary", SID, "", "line 1\nline 2")
    assert parse_head(f"LOWASS meeting facts ({SID}) Budget talk\nNUMBERS") == ("facts", SID, "Budget talk", "NUMBERS")
    assert parse_head(f"LOWASS meeting facts ({SID})") == ("facts", SID, "", "")


@pytest.mark.parametrize("text", ["", "Something else", "LOWASS meeting notes (x)\nbody", "LOWASS meeting summary ()\nb"])
def test_parse_head_ignores_other_memories(text: str) -> None:
    assert parse_head(text) is None


def test_build_content_keeps_body_and_round_trips() -> None:
    body = "**1. Topics**\n- a\n\n- b\n"
    new = build_content("summary", SID, "Migration plan", body)
    assert new == f"LOWASS meeting summary ({SID}) Migration plan\n{body}"
    assert parse_head(new) == ("summary", SID, "Migration plan", body)
    assert build_content("facts", SID, "", "x") == f"LOWASS meeting facts ({SID})\nx"


def test_to_record_skips_superseded_and_foreign_memories() -> None:
    record = to_record(mem("m1", "summary", SID))
    assert record is not None and record.label == "summary" and record.project == "ACME" and record.agent_id == "mirek"
    assert to_record(mem("m1", "summary", SID, isLatest=False)) is None
    assert to_record({"id": "m2", "content": "plain note", "isLatest": True}) is None
    assert to_record({"content": "LOWASS meeting facts (s)\nb"}) is None


def test_group_by_sid_orders_meetings_and_picks_sources() -> None:
    groups = group_by_sid([mem("a", "facts", OTHER), mem("b", "summary", SID, "SUM"), mem("c", "facts", SID, "FACTS"),
                           mem("d", "facts", "x", isLatest=False)])
    assert [g.sid for g in groups] == [SID, OTHER]
    assert groups[0].source_text() == "SUM"
    assert groups[1].source_text() == "BODY line"
    assert [r.id for r in groups[0].untitled] == ["b", "c"]


def test_group_with_a_titled_record_reuses_that_title() -> None:
    g = group_by_sid([mem("a", "facts", SID, title="Known"), mem("b", "summary", SID)])[0]
    assert g.existing_title == "Known"
    assert [r.id for r in g.untitled] == ["b"]
    assert propose(g, lambda _t: pytest.fail("no LLM call expected")) == ("Known", "")


@pytest.mark.parametrize(("raw", "title"), [
    ("Migration to the cloud", "Migration to the cloud"),
    ('"Migration to the cloud."', "Migration to the cloud"),
    ("Title: **Schuzka o rozpoctu**\nextra line", "Schuzka o rozpoctu"),
    ("one two three four five six seven eight nine ten", "one two three four five six seven eight"),
    ("NONE", ""), ("none.", ""), ("   ", ""),
])
def test_clean_title(raw: str, title: str) -> None:
    assert clean_title(raw) == title


def test_propose_skips_titled_empty_and_contentless_meetings() -> None:
    assert propose(Group(SID), lambda _t: "x") == ("", "already titled")
    assert propose(group_by_sid([mem("a", "summary", SID, body="  \n")])[0], lambda _t: "x") == ("", "no text")
    assert propose(group_by_sid([mem("a", "summary", SID)])[0], lambda _t: "NONE") == ("", "no real content")
    seen: list[str] = []
    group = group_by_sid([mem("a", "summary", SID, "TEXT"), mem("b", "facts", SID, "F")])[0]
    assert propose(group, lambda t: seen.append(t) or "A title") == ("A title", "")
    assert seen == ["TEXT"]
