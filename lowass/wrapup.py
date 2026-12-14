# lowass/wrapup.py
"""End of a meeting: the summary (shown in the window), then the slow store and embedding part."""
from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from .call_title import read_teams_title
from .meeting_closed import Closed, meeting_text
from .summary import split_title, summarise, worth_summarising

log = logging.getLogger("lowass.wrapup")


def finish_meeting(cfg: Any, post: Callable[[str, str], None], meeting: Any, idle_status: Callable[[], str],
                   closed: Closed, agent: Any, show: bool = True, read_title: Callable[[], str] = read_teams_title) -> None:
    summary, llm_title = "", ""
    try:
        if (cfg.section("memory").get("summary_on_end", True) and agent is not None
                and worth_summarising(closed.lines)):
            post("status", "summarising the meeting...")
            name = cfg.projects().get(closed.project, {}).get("name", closed.project)
            llm_title, summary = split_title(summarise(agent, cfg.section("prompts")["summary"], name, meeting_text(closed.path)))
            if summary and show:
                post("bot", f"[summary {closed.sid}]\n{summary}")
    except Exception:
        log.exception("summary failed")
        post("err", "Summary failed (see the log). The transcript and chat are saved.")
    try:
        # the Teams title wins; the window may have been missed at the start, so it is read once more here
        meeting.finish(closed, summary, title=closed.title or read_title() or llm_title)
    except Exception:
        log.exception("storing the meeting failed")
        post("err", "Storing the meeting in the memory failed (see the log). The files are saved.")
    post("status", idle_status())
