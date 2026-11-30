# tests/test_ui_parts.py
from lowass.ui_parts import flow_rows, parse_caption, parse_translation


def _width(label: str, char_px: int = 7) -> int:
    return len(label) * char_px + 2 * 2 + 2 * 2 + 2


def test_flow_rows_empty():
    assert flow_rows([], 300, 7) == []


def test_flow_rows_one_row():
    assert flow_rows(["Sum", "Ask", "Go"], 400, 7) == [[0, 1, 2]]


def test_flow_rows_wraps_when_a_row_would_exceed_the_width():
    labels = ["abcd", "abcd", "abcd"]
    width = _width("abcd") * 2  # exactly two fit
    assert flow_rows(labels, width, 7) == [[0, 1], [2]]
    assert flow_rows(labels, width - 1, 7) == [[0], [1], [2]]


def test_flow_rows_label_wider_than_window_gets_own_row():
    assert flow_rows(["ab", "a very long label", "cd"], 60, 7) == [[0], [1], [2]]


def test_flow_rows_uses_pad():
    assert flow_rows(["a", "a"], 2 * _width("a", 7) - 1, 7, pad_px=2) == [[0], [1]]
    assert flow_rows(["a", "a"], 2 * _width("a", 7) - 1, 7, pad_px=0) == [[0, 1]]


def test_parse_caption_splits_and_keeps_tabs_in_text():
    assert parse_caption("Bob\tfinal\thello\tworld") == ("Bob", "final", "hello\tworld")
    assert parse_caption("Bob\tpartial\t") == ("Bob", "partial", "")


def test_parse_caption_malformed_returns_empty():
    for bad in ("", "Bob", "Bob\tfinal", "Bob\tmaybe\ttext", "\tfinal\ttext"):
        assert parse_caption(bad) == ("", "", "")


def test_parse_translation():
    assert parse_translation("Bob\tahoj\tsvete") == ("Bob", "ahoj", "svete")  # the third field is the source sentence
    assert parse_translation("Bob\tahoj") == ("Bob", "ahoj", "")  # the old two-field form still works
    for bad in ("", "Bob", "\ttext"):
        assert parse_translation(bad) == ("", "", "")
