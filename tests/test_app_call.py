# tests/test_app_call.py
"""CallAssist (lowass/app_call.py): what a call start / end does, and when the watcher exists at all."""
from __future__ import annotations

import sys
import threading
from types import SimpleNamespace
from typing import ClassVar

from lowass import app_call
from lowass.app_call import CallAssist


class FakeCfg:
    def __init__(self, call: dict):
        self.call = call

    def section(self, name: str) -> dict:
        return self.call if name == "call" else {}


def make_app(private: bool, lines: int, picker: bool, call: dict | None = None):
    flow = SimpleNamespace(private=threading.Event())
    if private:
        flow.private.set()
    posts: list[tuple[str, str]] = []
    privates: list[tuple] = []
    return SimpleNamespace(
        cfg=FakeCfg(call if call is not None else {}), stop=threading.Event(), flow=flow,
        meeting=SimpleNamespace(lines=lines, title=""), choice=SimpleNamespace(ask_if_wanted=lambda: picker),
        controls=SimpleNamespace(set_private=lambda *a, **k: privates.append((a, k))),
        ui=SimpleNamespace(post=lambda kind, text="": posts.append((kind, text))), posts=posts, privates=privates)


def test_start_waiting_new_meeting_with_picker_raises_and_leaves_private_to_the_picker():
    app = make_app(True, 0, True)
    CallAssist(app).on_start()
    assert ("raise", "") in app.posts
    assert app.privates == []


def test_start_waiting_new_meeting_without_picker_listens():
    app = make_app(True, 0, False)
    CallAssist(app).on_start()
    assert ("raise", "") in app.posts
    assert app.privates == [((False,), {"sync_button": True, "ask": False})]
    assert ("bot", "Call detected: listening.") in app.posts


def test_start_while_listening_does_nothing():
    app = make_app(False, 0, True)
    CallAssist(app).on_start()
    assert app.posts == [] and app.privates == []


def test_start_paused_in_the_middle_of_a_meeting_does_nothing():
    app = make_app(True, 5, True)
    CallAssist(app).on_start()
    assert app.posts == [] and app.privates == []


def test_end_while_listening_offers_to_close():
    app = make_app(False, 5, False)
    CallAssist(app).on_end()
    assert app.posts == [("offer_close", "")]


def test_end_while_private_does_nothing():
    app = make_app(True, 5, False)
    CallAssist(app).on_end()
    assert app.posts == []


def test_end_of_an_empty_meeting_does_nothing():
    app = make_app(False, 0, False)
    CallAssist(app).on_end()
    assert app.posts == []


class FakeWatch:
    created: ClassVar[list[tuple]] = []

    def __init__(self, *args):
        FakeWatch.created.append(args)

    def run(self) -> None:
        pass


def test_watcher_is_created_on_windows_with_the_config_values(monkeypatch):
    FakeWatch.created = []
    monkeypatch.setattr(app_call, "CallWatch", FakeWatch)
    monkeypatch.setattr(sys, "platform", "win32")
    app = make_app(True, 0, False, {"enabled": True, "end_sec": 5})
    CallAssist(app).start()
    for thread in threading.enumerate():
        if thread.name == "call-watch":
            thread.join(2)
    assert len(FakeWatch.created) == 1
    key, start_sec, end_sec, poll_sec, on_start, on_end, stop = FakeWatch.created[0]
    assert (key, start_sec, end_sec, poll_sec) == ("MSTeams_8wekyb3d8bbwe", 2.0, 5.0, 1.0)
    assert stop is app.stop and on_start.__func__ is CallAssist.on_start and on_end.__func__ is CallAssist.on_end


def test_watcher_is_not_created_off_windows(monkeypatch):
    FakeWatch.created = []
    monkeypatch.setattr(app_call, "CallWatch", FakeWatch)
    monkeypatch.setattr(sys, "platform", "linux")
    CallAssist(make_app(True, 0, False, {"enabled": True})).start()
    assert FakeWatch.created == []
    assert app_call.call_enabled(FakeCfg({"enabled": True})) is False


def test_watcher_is_not_created_when_disabled(monkeypatch):
    FakeWatch.created = []
    monkeypatch.setattr(app_call, "CallWatch", FakeWatch)
    monkeypatch.setattr(sys, "platform", "win32")
    CallAssist(make_app(True, 0, False, {"enabled": False})).start()
    assert FakeWatch.created == []
    assert app_call.call_enabled(FakeCfg({"enabled": False})) is False
