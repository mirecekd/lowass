# lowass/call_watch.py
"""Detect a Teams call start/end from the Windows microphone consent registry.

Teams holds the microphone for the whole call (also while muted): LastUsedTimeStop is 0
while the microphone is in use and non-zero after it was released.
"""
from __future__ import annotations

import logging
import sys
import threading
import time
from collections.abc import Callable

log = logging.getLogger("lowass.call")

_MIC_KEY = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"


def read_mic_in_use(app_key: str) -> bool | None:
    """True when the app holds the microphone, False when released, None when unknown."""
    if sys.platform != "win32":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{_MIC_KEY}\\{app_key}") as key:
            stop, _ = winreg.QueryValueEx(key, "LastUsedTimeStop")
        return int(stop) == 0
    except OSError:
        return None


class CallDetector:
    """Debounced idle/in-call state machine; pure, the caller passes the time."""

    def __init__(self, start_sec: float, end_sec: float) -> None:
        self.start_sec = start_sec
        self.end_sec = end_sec
        self.in_call = False
        self._since: float | None = None  # when the opposite reading began

    def feed(self, in_use: bool | None, now: float) -> str | None:
        if in_use is None:
            return None
        if in_use == self.in_call:
            self._since = None
            return None
        if self._since is None:
            self._since = now
        needed = self.end_sec if self.in_call else self.start_sec
        if now - self._since < needed:
            return None
        self.in_call = in_use
        self._since = None
        return "start" if in_use else "end"


class CallWatch:
    """Polls the registry and calls on_start / on_end on debounced transitions."""

    def __init__(
        self,
        app_key: str,
        start_sec: float,
        end_sec: float,
        poll_sec: float,
        on_start: Callable[[], None],
        on_end: Callable[[], None],
        stop: threading.Event,
        reader: Callable[[str], bool | None] = read_mic_in_use,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.app_key = app_key
        self.poll_sec = poll_sec
        self.on_start = on_start
        self.on_end = on_end
        self.stop = stop
        self.reader = reader
        self.clock = clock
        self.detector = CallDetector(start_sec, end_sec)

    def step(self) -> None:
        event = self.detector.feed(self.reader(self.app_key), self.clock())
        if event is None:
            return
        callback = self.on_start if event == "start" else self.on_end
        try:
            callback()
        except Exception:
            log.exception("call %s callback failed", event)

    def run(self) -> None:
        while not self.stop.wait(self.poll_sec):
            self.step()
