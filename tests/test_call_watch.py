# tests/test_call_watch.py
"""Call detection from the microphone registry: debounce logic and the polling loop."""
import sys
import threading

from lowass import call_watch
from lowass.call_watch import CallDetector, CallWatch, read_mic_in_use


def feed_all(det, readings):
    """readings: (time, in_use) pairs; returns the (time, event) pairs fired."""
    return [(t, e) for t, v in readings if (e := det.feed(v, t)) is not None]


def test_start_fires_after_threshold_once():
    det = CallDetector(5, 10)
    out = feed_all(det, [(0, True), (4, True), (5, True), (6, True), (60, True)])
    assert out == [(5, "start")]


def test_short_true_flicker_does_not_start():
    det = CallDetector(5, 10)
    out = feed_all(det, [(0, True), (3, True), (4, False), (8, True), (11, True), (12, False)])
    assert out == []


def test_end_fires_after_threshold_once():
    det = CallDetector(1, 10)
    out = feed_all(det, [(0, True), (1, True), (2, False), (11, False), (12, False), (50, False)])
    assert out == [(1, "start"), (12, "end")]


def test_short_false_gap_does_not_end_call():
    det = CallDetector(1, 10)
    out = feed_all(det, [(0, True), (1, True), (2, False), (8, False), (9, True), (30, True)])
    assert out == [(1, "start")]
    assert det.in_call


def test_none_readings_are_ignored():
    det = CallDetector(5, 10)
    out = feed_all(det, [(0, True), (2, None), (4, None), (5, True)])
    assert out == [(5, "start")]
    out = feed_all(det, [(6, False), (10, None), (15, None), (16, False)])
    assert out == [(16, "end")]


def make_watch(readings, on_start, on_end, stop=None):
    """CallWatch fed by a scripted reader; the clock advances 1 s per reading."""
    values = iter(readings)
    ticks = iter(range(1000))
    return CallWatch(
        "MSTeams_8wekyb3d8bbwe", 2, 3, 0.0, on_start, on_end,
        stop or threading.Event(), reader=lambda key: next(values), clock=lambda: float(next(ticks)),
    )


def test_step_calls_callbacks():
    calls = []
    watch = make_watch([True, True, True, False, False, False, False], lambda: calls.append("s"), lambda: calls.append("e"))
    for _ in range(7):
        watch.step()
    assert calls == ["s", "e"]


def test_callback_exception_does_not_stop_loop():
    calls = []
    stop = threading.Event()

    def boom():
        calls.append("s")
        raise RuntimeError("boom")

    readings = [True, True, True, False, False, False, False]
    values = iter(readings)

    def reader(key):
        try:
            return next(values)
        except StopIteration:
            stop.set()
            return None

    ticks = iter(range(1000))
    watch = CallWatch(
        "k", 2, 3, 0.0, boom, lambda: calls.append("e"), stop,
        reader=reader, clock=lambda: float(next(ticks)),
    )
    watch.run()
    assert calls == ["s", "e"]


def test_read_mic_in_use_none_off_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert read_mic_in_use("MSTeams_8wekyb3d8bbwe") is None
    assert call_watch.read_mic_in_use("anything") is None
