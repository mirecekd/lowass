# tests/test_call_title.py
"""lowass/call_title.py: the pure title logic. The Windows reader (EnumWindows) cannot run on Linux and is NOT tested here."""
from types import SimpleNamespace

import pytest

from lowass import call_title
from lowass.call_title import (
    clean_teams_title,
    pick_title,
    read_teams_title,
    remember_title,
)


@pytest.mark.parametrize("raw, expected", [
    ("Sprint planning | Microsoft Teams", "Sprint planning"),
    ("Sprint planning - Microsoft Teams", "Sprint planning"),
    ("  Weekly   sync  | microsoft teams ", "Weekly sync"),
    ("Sprint planning", "Sprint planning"),
    ("Chat | Microsoft Teams", ""),
    ("Calendar | Microsoft Teams", ""),
    ("Chat | John Novak | Microsoft Teams", ""),
    ("Microsoft Teams", ""),
    ("", ""),
    ("   ", ""),
])
def test_clean_teams_title(raw, expected):
    assert clean_teams_title(raw) == expected


def test_a_very_long_title_is_capped():
    assert len(clean_teams_title("x" * 500 + " | Microsoft Teams")) == call_title.MAX_LEN


def test_pick_title_takes_the_longest_real_title_of_a_teams_window_only():
    windows = [("Notes | Editor", "notepad.exe"), ("Chat | Microsoft Teams", "ms-teams.exe"),
               ("Sprint | Microsoft Teams", "ms-teams.exe"), ("Sprint planning ACME | Microsoft Teams", "MS-Teams.exe"),
               ("A very long browser title about something else", "chrome.exe")]
    assert pick_title(windows) == "Sprint planning ACME"
    assert pick_title([("Chat | Microsoft Teams", "ms-teams.exe")]) == ""
    assert pick_title([]) == ""


def test_the_reader_is_empty_off_windows(monkeypatch):
    monkeypatch.setattr(call_title.sys, "platform", "linux")
    assert read_teams_title() == ""


def test_the_reader_never_raises(monkeypatch):
    def boom():
        raise OSError("no windows")

    monkeypatch.setattr(call_title.sys, "platform", "win32")
    monkeypatch.setattr(call_title, "_visible_windows", boom)
    assert read_teams_title() == ""


def test_the_title_is_stored_on_the_meeting_once():
    meeting = SimpleNamespace(title="")
    remember_title(meeting, lambda: "")
    assert meeting.title == ""
    remember_title(meeting, lambda: "Kickoff")
    remember_title(meeting, lambda: "Other")
    assert meeting.title == "Kickoff"
