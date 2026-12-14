# lowass/app_call.py
"""Call detection: when a Teams call starts LOWASS comes to the front, offers the projects and starts listening; when the
call ends it offers to close the meeting. Private is the 'waiting for a call' state (the watcher itself is call_watch.py)."""
from __future__ import annotations

import logging
import sys
import threading
from typing import Any

from .call_title import remember_title
from .call_watch import CallWatch

log = logging.getLogger("lowass.call")
WAITING = "Waiting for a call (Private is on). Press Private to listen without a call."
_DEFAULTS = {"app": "MSTeams_8wekyb3d8bbwe", "start_sec": 2.0, "end_sec": 8.0, "poll_sec": 1.0}


def call_enabled(cfg: Any) -> bool:
    """`[call].enabled` and a platform that has the microphone consent store (Windows)."""
    return bool(cfg.section("call").get("enabled", True)) and sys.platform == "win32"


class CallAssist:
    def __init__(self, app: Any):
        self.app = app

    def start(self) -> None:
        """Starts the watcher thread (nothing happens when the feature is off or this is not Windows)."""
        if not call_enabled(self.app.cfg):
            return
        sec = self.app.cfg.section("call")
        watch = CallWatch(str(sec.get("app", _DEFAULTS["app"])), float(sec.get("start_sec", _DEFAULTS["start_sec"])),
                          float(sec.get("end_sec", _DEFAULTS["end_sec"])), float(sec.get("poll_sec", _DEFAULTS["poll_sec"])),
                          self.on_start, self.on_end, self.app.stop)
        threading.Thread(target=watch.run, daemon=True, name="call-watch").start()

    def on_start(self) -> None:
        """Watcher thread. Only a brand-new meeting that waits in Private reacts: otherwise the user is listening already
        or paused in the middle of a meeting on purpose."""
        app = self.app
        if not app.flow.private.is_set() or app.meeting.lines != 0:
            return
        log.info("call detected")
        remember_title(app.meeting)
        app.ui.post("raise", "")
        app.ui.post("status", "call detected")
        if app.choice.ask_if_wanted():  # the picker is shown; its choice leaves Private (closing it keeps Private on)
            return
        app.controls.set_private(False, sync_button=True, ask=False)
        app.ui.post("bot", "Call detected: listening.")

    def on_end(self) -> None:
        """Watcher thread: a meeting that was listened to is offered for closing."""
        app = self.app
        if app.flow.private.is_set() or app.meeting.lines == 0:
            return
        log.info("call ended")
        app.ui.post("offer_close", "")
