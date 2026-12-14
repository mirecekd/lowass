# tests/test_summary_title.py
from lowass.summary import TITLE_MAX, split_title


def test_the_title_line_is_split_from_the_body():
    assert split_title("TITLE: Sprint planning\n\n1. Topics\n- a") == ("Sprint planning", "1. Topics\n- a")


def test_no_title_line_leaves_the_summary_as_it_is():
    assert split_title("  1. Topics\n- a \n") == ("", "1. Topics\n- a")
    assert split_title("") == ("", "")
    assert split_title("Topics: TITLE: x") == ("", "Topics: TITLE: x")


def test_the_title_is_one_short_line_and_the_keyword_ignores_case():
    title, body = split_title("title:   a   b\tc  \nbody")
    assert (title, body) == ("a b c", "body")
    long, _ = split_title("TITLE: " + "x" * 200 + "\nbody")
    assert len(long) == TITLE_MAX


def test_a_title_only_answer_has_an_empty_body():
    assert split_title("TITLE: Only") == ("Only", "")
