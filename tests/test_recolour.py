# tests/test_recolour.py
"""The recolour walker on a fake widget tree (no Tk): widget options, Text tags, canvas items, nested windows."""
from tkinter import TclError

import pytest

from lowass import theme
from lowass.recolour import recolour, themed

N, D = theme.NIGHT, theme.DAY


class Fake:
    def __init__(self, options=None, children=(), tags=None, items=None):
        self.options = dict(options or {})
        self.children = list(children)
        self.tags = tags or {}
        self.items = items or {}
        if tags is not None:
            self.tag_names = lambda: list(self.tags)
        if items is not None:
            self.find_all = lambda: list(self.items)

    def cget(self, option):
        if option not in self.options:
            raise TclError(f"unknown option {option}")
        return self.options[option]

    def configure(self, **kw):
        for k in kw:
            assert k in self.options
        self.options.update(kw)

    def winfo_children(self):
        return self.children

    def tag_cget(self, tag, option):
        return self.tags[tag].get(option, "")

    def tag_configure(self, tag, **kw):
        self.tags[tag].update(kw)

    def itemcget(self, item, option):
        return self.items[item].get(option, "")

    def itemconfigure(self, item, **kw):
        self.items[item].update(kw)


def tree():
    text = Fake({"background": N["surface"], "foreground": N["text"], "insertbackground": N["text"]},
                tags={"you": {"foreground": N["you"]}, "x": {"foreground": "", "background": N["bg"]}})
    canvas = Fake({"background": N["bg"]}, items={1: {"fill": N["blue"], "outline": ""}})
    popup = Fake({"background": N["bg"], "highlightbackground": N["blue"]}, [Fake({"foreground": N["final"]}), canvas])
    root = Fake({"background": N["bg"]}, [Fake({"background": N["bg"], "foreground": "SystemButtonText"}), text, popup])
    return root, text, canvas, popup


def test_night_to_day_maps_options_tags_canvas_items_and_nested_windows():
    root, text, canvas, popup = tree()
    recolour(root, "night", "day")
    assert root.options["background"] == D["bg"]
    assert root.children[0].options == {"background": D["bg"], "foreground": "SystemButtonText"}  # system colour stays
    assert text.options == {"background": D["surface"], "foreground": D["text"], "insertbackground": D["text"]}
    assert text.tags["you"]["foreground"] == D["you"] and text.tags["x"]["background"] == D["bg"]
    assert text.tags["x"]["foreground"] == ""
    assert canvas.items[1] == {"fill": D["blue"], "outline": ""} and canvas.options["background"] == D["bg"]
    assert popup.options["highlightbackground"] == D["blue"] and popup.children[0].options["foreground"] == D["final"]


def test_day_and_back_gives_the_night_tree_again():
    root, text, canvas, _popup = tree()
    recolour(root, "night", "day")
    recolour(root, "day", "night")
    assert root.options["background"] == N["bg"] and text.options["foreground"] == N["text"]
    assert text.tags["you"]["foreground"] == N["you"] and canvas.items[1]["fill"] == N["blue"]


def test_a_colour_that_is_not_in_the_palette_is_left_alone():
    widget = Fake({"background": "#123456", "foreground": "white"})
    recolour(widget, "night", "day")
    assert widget.options == {"background": "#123456", "foreground": "white"}


def test_capital_hex_is_found_and_the_same_mode_changes_nothing():
    widget = Fake({"background": N["bg"].upper()})
    recolour(widget, "night", "night")
    assert widget.options["background"] == N["bg"].upper()
    recolour(widget, "night", "day")
    assert widget.options["background"] == D["bg"]


@pytest.mark.parametrize("mode,expected", [("night", N["bg"]), ("day", D["bg"])])
def test_themed_gives_a_new_window_the_current_mode(mode, expected):
    window = Fake({"background": N["bg"]})
    try:
        theme.set_mode(mode)
        themed(window)
    finally:
        theme.set_mode("night")
    assert window.options["background"] == expected


class FakeStyle:
    def __init__(self):
        self.base = {"fieldbackground": "white", "foreground": "black", "background": "grey", "arrowcolor": "",
                     "selectbackground": "blue"}
        self.configured, self.mapped = [], []

    def lookup(self, _style, option, _state=None):
        return self.base[option]

    def configure(self, name, **kw):
        self.configured.append((name, kw))

    def map(self, name, query_opt=None, **kw):
        if query_opt is not None:
            return [("disabled", "grey")]
        self.mapped.append((name, kw))
        return None


def test_ttk_night_at_start_touches_nothing():
    from lowass.recolour import apply_ttk

    style = FakeStyle()
    apply_ttk(style, "night", {})
    assert style.configured == [] and style.mapped == []


def test_ttk_style_gets_the_day_palette_and_night_restores_the_theme_values():
    from lowass.recolour import apply_ttk

    style, original = FakeStyle(), {}
    apply_ttk(style, "day", original)
    assert style.configured[0] == ("TCombobox", {"fieldbackground": D["surface"], "foreground": D["text"],
                                                 "background": D["bg"], "arrowcolor": D["text"],
                                                 "selectbackground": D["heading"]})
    assert style.mapped[0][1]["fieldbackground"] == [("readonly", D["surface"])]
    apply_ttk(style, "night", original)
    assert style.configured[-1][0] == "TScrollbar"
    assert style.configured[-1][1] == {"fieldbackground": "white", "foreground": "black", "background": "grey",
                                       "selectbackground": "blue"}  # the empty arrowcolor is not written back
    assert style.mapped[-1][1] == {"fieldbackground": [("disabled", "grey")], "foreground": [("disabled", "grey")]}
