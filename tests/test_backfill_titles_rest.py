# tests/test_backfill_titles_rest.py
"""scripts/backfill_titles_rest: the REST calls of the title backfill, with an injected request function (no network)."""
from __future__ import annotations

import pytest

from scripts.backfill_titles_rest import Rest, RestError, read_secret

SECRET = "s3cret-" + "value"


class Resp:
    def __init__(self, status: int, data: object) -> None:
        self.status_code, self._data = status, data

    def json(self) -> object:
        return self._data


def answer(status: int, data: object):
    return lambda *a, **k: Resp(status, data)


def test_list_follows_the_cursor_and_sends_the_secret_only_in_the_header() -> None:
    pages = {"": {"memories": [{"id": "1"}], "nextCursor": "c2"}, "c2": {"memories": [{"id": "2"}], "nextCursor": None}}
    seen: list[tuple] = []

    def request(method: str, url: str, headers: dict, params, json, timeout) -> Resp:
        seen.append((method, url, headers["Authorization"], params))
        return Resp(200, pages[(params or {}).get("cursor", "")])

    rest = Rest("http://h:3111", SECRET, request=request)
    assert [m["id"] for m in rest.list_memories()] == ["1", "2"]
    assert seen[0][:3] == ("GET", "http://h:3111/agentmemory/memories", f"Bearer {SECRET}")
    assert seen[0][3]["agentId"] == "*" and seen[0][3]["latest"] == "true" and seen[1][3]["cursor"] == "c2"
    assert all(SECRET not in str(s[1]) + str(s[3]) for s in seen)


def test_errors_never_leak_the_secret() -> None:
    def boom(*a, **k):
        raise ConnectionError(f"cannot reach http://h with Bearer {SECRET}")

    with pytest.raises(RestError) as err:
        Rest("http://h:3111/agentmemory", SECRET, request=boom).list_memories()
    assert SECRET not in str(err.value) and "***" in str(err.value)
    with pytest.raises(RestError, match="HTTP 500: bad"):
        Rest("http://h", "s", request=answer(500, {"error": "bad"})).remember({"content": "x"})


def test_get_forget_and_remember_answers() -> None:
    assert Rest("http://h", "s", request=answer(404, {"error": "no"})).get("m") is None
    assert Rest("http://h", "s", request=answer(200, {"memory": {"id": "m"}})).get("m") == {"id": "m"}
    assert Rest("http://h", "s", request=answer(200, {"success": True, "deleted": 1})).forget("m") is True
    assert Rest("http://h", "s", request=answer(200, {"success": True, "deleted": 0})).forget("m") is False
    saved = {"success": True, "memory": {"id": "n1", "supersedes": []}}
    assert Rest("http://h", "s", request=answer(201, saved)).remember({"content": "x"})["id"] == "n1"
    with pytest.raises(RestError):
        Rest("http://h", "s", request=answer(201, {"success": False})).remember({"content": "x"})


def test_read_secret_prefers_the_environment(tmp_path) -> None:
    (tmp_path / ".agentmemory").mkdir()
    (tmp_path / ".agentmemory" / "secret").write_text("from-file\n", encoding="utf-8")
    assert read_secret({"AGENTMEMORY_SECRET": " from-env "}, tmp_path) == "from-env"
    assert read_secret({}, tmp_path) == "from-file"
    assert read_secret({}, tmp_path / "none") == ""
