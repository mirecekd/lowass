# tests/test_backfill_titles.py
"""scripts/backfill_titles: the apply order (create first, delete last) and the dry run, against an in-memory fake server."""
from __future__ import annotations

import argparse
import io

from scripts import backfill_titles as bt
from scripts.backfill_titles_core import apply_record, group_by_sid
from scripts.backfill_titles_rest import Rest

SID = "20261125-094628158"
OTHER = "20261126-100021485"


def mem(mid: str, label: str, sid: str, body: str = "BODY line", title: str = "", **extra) -> dict:
    head = f"LOWASS meeting {label} ({sid})" + (f" {title}" if title else "")
    return {"id": mid, "content": f"{head}\n{body}", "project": "ACME", "type": "fact", "agentId": "mirek", "isLatest": True,
            "concepts": ["lowass", f"lowass-{label}", f"lowass-meeting-{sid}"], **extra}


class FakeRest(Rest):
    """In-memory agentmemory; remember supersedes a latest memory with the same concepts when `supersede` is on."""

    def __init__(self, memories: list[dict], supersede: bool = True, fail_forget: bool = False, corrupt_new: bool = False):
        self.store = {m["id"]: dict(m) for m in memories}
        self.supersede, self.fail_forget, self.corrupt_new = supersede, fail_forget, corrupt_new
        self.calls: list[tuple[str, str]] = []

    def list_memories(self) -> list[dict]:
        return [m for m in self.store.values() if m["isLatest"]]

    def get(self, memory_id: str) -> dict | None:
        return self.store.get(memory_id)

    def remember(self, payload: dict) -> dict:
        new_id = f"new{len(self.store)}"
        old = [m["id"] for m in self.store.values() if m["isLatest"] and m["concepts"] == payload["concepts"]]
        content = payload["content"] + ("!" if self.corrupt_new else "")
        self.store[new_id] = {**payload, "id": new_id, "content": content, "isLatest": True,
                              "supersedes": old if self.supersede else []}
        for oid in old if self.supersede else []:
            self.store[oid]["isLatest"] = False
        self.calls.append(("remember", new_id))
        return self.store[new_id]

    def forget(self, memory_id: str) -> bool:
        self.calls.append(("forget", memory_id))
        return not self.fail_forget and self.store.pop(memory_id, None) is not None


def first_record(rest: FakeRest):
    return group_by_sid(rest.list_memories())[0].records[0]


def test_apply_record_creates_the_titled_copy_before_deleting() -> None:
    rest = FakeRest([mem("old", "summary", SID, "BODY")], supersede=False)
    status = apply_record(rest, first_record(rest), "Cloud plan")
    assert status.startswith("ok new1") and "deleted" in status
    assert [c[0] for c in rest.calls] == ["remember", "forget"]
    new = rest.store["new1"]
    assert new["content"] == f"LOWASS meeting summary ({SID}) Cloud plan\nBODY"
    assert (new["project"], new["type"], new["agentId"]) == ("ACME", "fact", "mirek")
    assert new["concepts"] == ["lowass", "lowass-summary", f"lowass-meeting-{SID}"]
    assert "old" not in rest.store


def test_apply_record_trusts_server_supersession_and_does_not_delete() -> None:
    rest = FakeRest([mem("old", "summary", SID, "BODY")])
    assert "superseded" in apply_record(rest, first_record(rest), "Cloud plan")
    assert [c[0] for c in rest.calls] == ["remember"]
    assert rest.store["old"]["isLatest"] is False and rest.store["old"]["content"].endswith("BODY")


def test_apply_record_keeps_old_when_new_is_not_confirmed_or_delete_fails() -> None:
    rest = FakeRest([mem("old", "summary", SID)], supersede=False, corrupt_new=True)
    assert apply_record(rest, first_record(rest), "T").startswith("NOT CONFIRMED")
    assert "old" in rest.store and ("forget", "old") not in rest.calls
    rest = FakeRest([mem("old", "summary", SID)], supersede=False, fail_forget=True)
    assert "could NOT be deleted" in apply_record(rest, first_record(rest), "T")
    assert "old" in rest.store


def test_apply_record_skips_a_memory_that_changed() -> None:
    rest = FakeRest([mem("old", "summary", SID, "BODY")])
    record = first_record(rest)
    rest.store["old"]["content"] += " edited"
    assert apply_record(rest, record, "T").startswith("SKIPPED")
    assert rest.calls == []


def args(**kw) -> argparse.Namespace:
    return argparse.Namespace(**{"apply": False, "limit": 0, **kw})


def test_dry_run_writes_nothing_and_prints_the_table() -> None:
    rest = FakeRest([mem("a", "summary", SID, "S1"), mem("b", "facts", SID, "F1"), mem("c", "summary", OTHER, "S2"),
                     mem("d", "facts", "20261127-000000000", title="Done already")])
    out = io.StringIO()
    code = bt.run(args(), rest, lambda t: "Title for " + t, out)
    text = out.getvalue()
    assert code == 0 and rest.calls == []
    assert f"{SID}  summary[ACME]+facts[ACME]  -> Title for S1" in text
    assert f"{OTHER}  summary[ACME]  -> Title for S2" in text
    assert "20261127" not in text and "dry run: nothing written" in text


def test_limit_and_contentless_meetings() -> None:
    rest = FakeRest([mem("a", "summary", SID), mem("c", "summary", OTHER)])
    out = io.StringIO()
    bt.run(args(limit=1), rest, lambda _t: "NONE", out)
    assert SID in out.getvalue() and "(skipped: no real content)" in out.getvalue() and OTHER not in out.getvalue()


def test_apply_titles_both_records_of_a_sid_with_one_llm_call_and_is_idempotent() -> None:
    rest = FakeRest([mem("a", "summary", SID, "S1", concepts=["s"]), mem("b", "facts", SID, "F1", concepts=["f"])])
    asked: list[str] = []
    assert bt.run(args(apply=True), rest, lambda t: asked.append(t) or "Cloud plan", io.StringIO()) == 0
    assert asked == ["S1"]
    heads = sorted(m["content"].split("\n")[0] for m in rest.list_memories())
    assert heads == [f"LOWASS meeting facts ({SID}) Cloud plan", f"LOWASS meeting summary ({SID}) Cloud plan"]
    out = io.StringIO()
    asked.clear()
    assert bt.run(args(apply=True), rest, lambda t: asked.append(t) or "x", out) == 0
    assert asked == [] and "0 not (fully) titled" in out.getvalue()


def test_llm_failure_is_reported_and_does_not_stop_the_table() -> None:
    rest = FakeRest([mem("a", "summary", SID), mem("c", "summary", OTHER)])

    def ask(text: str) -> str:
        raise RuntimeError("boom")

    out = io.StringIO()
    assert bt.run(args(), rest, ask, out) == 1
    assert out.getvalue().count("LLM failed") == 2
