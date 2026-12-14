# tests/test_wrapup_title.py
"""wrapup.finish_meeting: the title (Teams first, the model's second) reaches the meeting, the window shows no TITLE line."""
from pathlib import Path
from types import SimpleNamespace

from lowass.meeting_closed import Closed
from lowass.wrapup import finish_meeting

ANSWER = "TITLE: Rozpocet 2027\n\n1. Topics\n- rozpocet"


class Cfg:
    def __init__(self, on=True):
        self.on = on

    def section(self, name):
        return {"memory": {"summary_on_end": self.on}, "prompts": {"summary": "P"}}[name]

    def projects(self):
        return {"acme": {"name": "ACME"}}


def run(tmp_path: Path, teams: str, on=True, closed_title="", answer=ANSWER):
    (tmp_path / "transcript.md").write_text("a\nb\nc\n", encoding="utf-8")
    seen, posts = {}, []
    meeting = SimpleNamespace(finish=lambda closed, summary, title="": seen.update(summary=summary, title=title))
    agent = SimpleNamespace(run=lambda *a, **k: answer)
    closed = Closed("s1", "acme", tmp_path, 3, "", closed_title)
    finish_meeting(Cfg(on), lambda k, t="": posts.append((k, t)), meeting, lambda: "idle", closed, agent, True, lambda: teams)
    return seen, posts


def test_the_model_title_is_used_without_a_teams_title_and_stays_out_of_the_summary(tmp_path):
    seen, posts = run(tmp_path, "")
    assert seen == {"summary": "1. Topics\n- rozpocet", "title": "Rozpocet 2027"}
    assert ("bot", "[summary s1]\n1. Topics\n- rozpocet") in posts


def test_the_teams_title_wins_over_the_model_title(tmp_path):
    assert run(tmp_path, "Sprint planning")[0]["title"] == "Sprint planning"
    assert run(tmp_path, "", closed_title="Captured")[0]["title"] == "Captured"


def test_a_teams_title_is_passed_even_when_the_summary_is_disabled(tmp_path):
    seen, _ = run(tmp_path, "Sprint planning", on=False)
    assert seen == {"summary": "", "title": "Sprint planning"}


def test_an_answer_without_a_title_line_is_kept_whole(tmp_path):
    seen, _ = run(tmp_path, "", answer="1. Topics\n- x")
    assert seen == {"summary": "1. Topics\n- x", "title": ""}
