"""Tests for reading Assignment cards. All HTML here is made up."""

from datetime import timedelta

import pytest
from bs4 import BeautifulSoup

from parse_to_assignments import (
    ISRAEL,
    Assignment,
    ParseError,
    card_lines,
    parse_assignment,
    parse_deadline,
)

CARD_HTML = """
<div id="action_div">
  <span>22/11/2026</span>
  <a>Homework 3</a>
  <span>0000000000 - Intro to Testing</span>
  <span>עד: 22-11-26, 23:59</span>
  <span>סטטוס: טרם הוגש</span>
</div>
"""


def test_card_lines_reads_visible_text():
    card = BeautifulSoup(CARD_HTML, "html.parser").find("div")
    assert card_lines(card) == [
        "22/11/2026",
        "Homework 3",
        "0000000000 - Intro to Testing",
        "עד: 22-11-26, 23:59",
        "סטטוס: טרם הוגש",
    ]


def test_parse_assignment_fields_and_key():
    card = BeautifulSoup(CARD_HTML, "html.parser").find("div")
    assignment = parse_assignment(card_lines(card))
    assert assignment.title == "Homework 3"
    assert assignment.course == "0000000000 - Intro to Testing"
    assert assignment.key == "0000000000 - Intro to Testing|Homework 3|22-11-26 23:59"


@pytest.mark.parametrize("text", ["עד: 22-11-26, 23:59", "עד: 22-11-26 23:59", "22-11-26,23:59"])
def test_parse_deadline_accepts_comma_or_not(text):
    deadline = parse_deadline(text)
    assert (deadline.year, deadline.month, deadline.day) == (2026, 11, 22)
    assert (deadline.hour, deadline.minute) == (23, 59)


def test_deadline_is_israel_time_in_winter_and_summer():
    assert parse_deadline("22-11-26, 23:59").utcoffset() == timedelta(hours=2)
    assert parse_deadline("22-07-26, 23:59").utcoffset() == timedelta(hours=3)
    assert parse_deadline("22-11-26, 23:59").tzinfo == ISRAEL


def test_label_letters_are_not_stripped_from_values():
    # The old .strip("עד:") could eat these letters; the regex can't.
    assert parse_deadline("עד: 01-12-26, 09:00").day == 1


def test_bad_deadline_names_the_assignment():
    with pytest.raises(ParseError, match="Intro to Testing - Homework 3"):
        parse_assignment(["x", "Homework 3", "Intro to Testing", "due soon"])


def test_short_card_raises_parse_error():
    with pytest.raises(ParseError):
        parse_assignment(["22/11/2026", "Homework 3"])


def test_assignment_is_comparable():
    a = parse_assignment(["d", "T", "C", "22-11-26, 23:59"])
    assert a == Assignment("C", "T", parse_deadline("22-11-26 23:59"))
