# tests/test_theme.py
"""The day and night palettes and the Windows setting (a fake winreg module, no registry needed)."""
import re
import sys
import types

import pytest

from lowass import theme

HEX = re.compile(r"^#[0-9a-f]{6}$")


def fake_winreg(monkeypatch, value=None, error=None):
    root = object()

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

    def open_key(root_key, path):
        assert root_key is root and path == theme.REGISTRY_KEY
        if error:
            raise error
        return Key()

    def query(_key, name):
        assert name == "AppsUseLightTheme"
        return value, 4

    mod = types.SimpleNamespace(HKEY_CURRENT_USER=root, OpenKey=open_key, QueryValueEx=query)
    monkeypatch.setitem(sys.modules, "winreg", mod)


def test_both_palettes_have_the_same_roles_and_valid_hex():
    assert theme.NIGHT.keys() == theme.DAY.keys()
    for palette in theme.PALETTES.values():
        assert all(HEX.match(v) for v in palette.values())


@pytest.mark.parametrize("name", ["night", "day"])
def test_no_two_roles_share_one_colour(name):
    values = list(theme.PALETTES[name].values())
    assert len(values) == len(set(values))


def test_value_map_goes_both_ways_without_loss():
    forward = theme.value_map("night", "day")
    back = theme.value_map("day", "night")
    assert len(forward) == len(theme.NIGHT)
    assert all(back[day] == night for night, day in forward.items())


def test_night_is_todays_look():
    assert theme.NIGHT["bg"] == "#1e1e1e" and theme.NIGHT["surface"] == "#252526" and theme.NIGHT["heading"] == "#e7ac80"
    assert theme.DAY["bg"] == "#f6efe6" and theme.DAY["heading"] == "#b8743d" and theme.DAY["private"] == "#c0392b"


def test_color_and_shown_follow_the_mode():
    try:
        theme.set_mode("day")
        assert theme.mode() == "day" and theme.color("bg") == "#f6efe6"
        assert theme.shown("#1E1E1E") == "#f6efe6" and theme.shown("#123456") == "#123456"
        theme.set_mode("nonsense")
        assert theme.mode() == "night" and theme.shown("#1e1e1e") == "#1e1e1e"
    finally:
        theme.set_mode("night")


@pytest.mark.parametrize("value,expected", [(1, "day"), (0, "night")])
def test_windows_setting(monkeypatch, value, expected):
    fake_winreg(monkeypatch, value=value)
    assert theme.detect_windows_mode() == expected


def test_windows_setting_missing_or_broken_is_night(monkeypatch):
    fake_winreg(monkeypatch, error=OSError("no key"))
    assert theme.detect_windows_mode() == "night"
    monkeypatch.setitem(sys.modules, "winreg", None)  # import fails (not Windows)
    assert theme.detect_windows_mode() == "night"


def test_no_hex_literal_outside_theme_py():
    """Every colour of the windows comes from theme.py, so the night -> day table is complete."""
    from pathlib import Path

    for path in Path(theme.__file__).parent.glob("*.py"):
        if path.name != "theme.py":
            assert not re.search(r"#[0-9a-fA-F]{6}\b", path.read_text(encoding="utf-8")), path.name


def test_every_colour_constant_of_the_windows_is_in_the_table():
    from lowass import popup, tooltip, ui_parts, ui_widgets

    table = theme.value_map("night", "day")
    used = [getattr(ui_parts, n) for n in ("PARTIAL_COLOR", "FINAL_COLOR", "TRANSLATION_COLOR", "PRIVATE_COLOR", "BACKGROUND",
                                           "SURFACE", "TEXT_COLOR", "ENTRY_BG", "ENTRY_FG", "ON_FILL", "FACTS_COLOR",
                                           "HEADING_COLOR")]
    used += [popup.BG, popup.FG, popup.ACCENT, tooltip.BG, tooltip.FG]
    used += list(ui_parts.DEBUG_COLORS.values()) + list(ui_widgets.LOG_COLORS.values())
    assert [c for c in used if c not in table] == []
