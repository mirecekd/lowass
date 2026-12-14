# lowass/call_title.py
"""The title of the Teams meeting, read from the title of the Teams window ('Sprint planning | Microsoft Teams').

`clean_teams_title` and `pick_title` are pure. `read_teams_title` is Windows-only (ctypes) and never raises."""
from __future__ import annotations

import logging
import sys
from collections.abc import Callable, Iterable
from typing import Any

log = logging.getLogger("lowass.call_title")

SUFFIXES = (" | Microsoft Teams", " - Microsoft Teams", " | Teams", " - Teams")
GENERIC = {"", "microsoft teams", "teams", "chat", "calendar", "activity", "calls", "files", "apps", "people", "teams and channels",
           "meeting compact view", "sharing control bar", "microsoft teams notification", "new meeting", "meet now"}
TEAMS_EXES = ("ms-teams.exe", "teams.exe", "msteams.exe")
MAX_LEN = 120


def clean_teams_title(raw: str) -> str:
    """'Sprint planning | Microsoft Teams' -> 'Sprint planning'. A generic title (Chat, Calendar, Microsoft Teams, empty, or a
    chat/section page like 'Chat | John | Microsoft Teams') is not a meeting title: ''."""
    title = " ".join((raw or "").split())
    for suffix in SUFFIXES:
        if title.lower().endswith(suffix.lower()):
            title = title[: -len(suffix)].strip()
            break
    if title.lower() in GENERIC or title.split("|")[0].strip().lower() in GENERIC:
        return ""
    return title[:MAX_LEN].strip()


def pick_title(windows: Iterable[tuple[str, str]]) -> str:
    """From (window title, exe name) of the visible windows: the longest cleaned, non-generic title of a Teams window."""
    best = ""
    for raw, exe in windows:
        if exe.lower() not in TEAMS_EXES:
            continue
        title = clean_teams_title(raw)
        if len(title) > len(best):
            best = title
    return best


def remember_title(meeting: Any, read: Callable[[], str] | None = None) -> None:
    """Stores the Teams title on the running meeting once: a title that is already there is kept."""
    if not meeting.title:
        meeting.title = (read or read_teams_title)()


def read_teams_title() -> str:
    """The meeting title from the visible Teams windows; '' when there is none, on other systems than Windows and on any error."""
    if sys.platform != "win32":
        return ""
    try:
        return pick_title(_visible_windows())
    except Exception:
        log.debug("reading the Teams window title failed", exc_info=True)
        return ""


def _visible_windows() -> list[tuple[str, str]]:  # pragma: no cover - needs Windows
    import ctypes
    from ctypes import wintypes

    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32  # type: ignore[attr-defined]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    found: list[tuple[str, str]] = []

    def exe_of(hwnd) -> str:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        handle = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ""
        try:
            buf, size = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
            ok = kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
            return buf.value.replace("/", "\\").rsplit("\\", 1)[-1] if ok else ""
        finally:
            kernel32.CloseHandle(handle)

    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)  # type: ignore[attr-defined]

    def visit(hwnd, _lparam) -> bool:
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                found.append((buf.value, exe_of(hwnd)))
        return True

    user32.EnumWindows(callback_type(visit), 0)
    return found
