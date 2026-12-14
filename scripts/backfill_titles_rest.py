# scripts/backfill_titles_rest.py
"""The four agentmemory REST calls the backfill needs (am_client.AgentMemoryClient has none of the list/get/forget calls).
Unlike am_client, this raises RestError: a one-off script must stop or report instead of silently going on."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

PREFIX = "/agentmemory"
PAGE = 1000
MAX_PAGES = 200  # a runaway cursor must not loop for ever


class RestError(RuntimeError):
    """A call failed (transport, HTTP status or an unexpected answer). The text never holds the secret."""


def read_secret(env: dict[str, str], home: Path | None = None) -> str:
    """AGENTMEMORY_SECRET from the environment, else ~/.agentmemory/secret; '' when neither exists."""
    value = env.get("AGENTMEMORY_SECRET", "").strip()
    if value:
        return value
    path = (home or Path.home()) / ".agentmemory" / "secret"
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


class Rest:
    def __init__(self, base_url: str, secret: str, timeout: float = 60.0, request: Callable[..., Any] | None = None):
        host = base_url.strip().rstrip("/")
        self.base = (host if host.endswith(PREFIX) else host + PREFIX)
        self.secret, self.timeout = secret, timeout
        self._request = request or httpx.request

    def _call(self, method: str, path: str, params: dict | None = None, body: dict | None = None) -> tuple[int, Any]:
        headers = {"Authorization": f"Bearer {self.secret}", "Content-Type": "application/json"}
        try:
            response = self._request(method, f"{self.base}/{path}", headers=headers, params=params, json=body,
                                     timeout=self.timeout)
            status = int(response.status_code)
            data = response.json()
        except Exception as exc:  # noqa: BLE001 - every failure becomes a RestError without the secret
            text = f"{type(exc).__name__}: {exc}"
            raise RestError(f"{method} {path} failed: {text.replace(self.secret, '***') if self.secret else text}") from None
        return status, data

    def _ok(self, method: str, path: str, params: dict | None = None, body: dict | None = None) -> dict:
        status, data = self._call(method, path, params, body)
        if not 200 <= status < 300 or not isinstance(data, dict):
            error = data.get("error") if isinstance(data, dict) else None
            raise RestError(f"{method} {path}: HTTP {status}" + (f": {error}" if isinstance(error, str) else ""))
        return data

    def list_memories(self) -> list[dict]:
        """GET /agentmemory/memories?latest=true&agentId=*&limit=1000[&cursor=...]: every latest memory of every project and
        agent (project is not given = all projects). Follows nextCursor page by page."""
        found: list[dict] = []
        cursor = ""
        for _ in range(MAX_PAGES):
            params = {"latest": "true", "agentId": "*", "limit": PAGE, **({"cursor": cursor} if cursor else {})}
            data = self._ok("GET", "memories", params)
            page = data.get("memories")
            if not isinstance(page, list):
                raise RestError("GET memories: the answer has no memories list")
            found.extend(m for m in page if isinstance(m, dict))
            cursor = data.get("nextCursor") if isinstance(data.get("nextCursor"), str) else ""
            if not cursor:
                return found
        raise RestError("GET memories: too many pages")

    def get(self, memory_id: str) -> dict | None:
        """GET /agentmemory/memories/<id> -> the full memory (the whole content), None when it does not exist (404)."""
        status, data = self._call("GET", f"memories/{memory_id}")
        if status == 404:
            return None
        if status != 200 or not isinstance(data, dict) or not isinstance(data.get("memory"), dict):
            raise RestError(f"GET memories/{memory_id}: HTTP {status}")
        return data["memory"]

    def remember(self, payload: dict) -> dict:
        """POST /agentmemory/remember -> the new memory. The server itself supersedes a latest memory of the same project
        whose text is >70% the same words (the old one stays, isLatest=false, the new one lists it in `supersedes`)."""
        data = self._ok("POST", "remember", body=payload)
        memory = data.get("memory")
        if data.get("success") is not True or not isinstance(memory, dict) or not isinstance(memory.get("id"), str):
            raise RestError("POST remember: the answer has no saved memory")
        return memory

    def forget(self, memory_id: str) -> bool:
        """POST /agentmemory/forget {memoryId} -> True when exactly that memory was deleted (irreversible)."""
        data = self._ok("POST", "forget", body={"memoryId": memory_id})
        return data.get("success") is True and data.get("deleted") == 1
