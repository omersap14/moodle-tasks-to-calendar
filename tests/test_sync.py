"""Tests for deciding Calendar changes. No Google API calls."""

from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from main_sync import (
    OPEN_COLOR,
    SUBMITTED_COLOR,
    SUBMITTED_PREFIX,
    build_event,
    plan_changes,
    read_assignments,
)
from parse_to_assignments import ISRAEL, Assignment

NOW = datetime(2026, 11, 20, 12, 0, tzinfo=ISRAEL)


def make(title="Homework 3", day=22):
    return Assignment("Intro to Testing", title, datetime(2026, 11, day, 23, 59, tzinfo=ISRAEL))


def as_existing(assignment, event_id="e1", status=None):
    event = build_event(assignment)
    event["id"] = event_id
    if status:
        event["extendedProperties"]["private"]["status"] = status
        if status == "submitted":
            event["summary"] = SUBMITTED_PREFIX + event["summary"]
    return event


def test_build_event_is_three_hours_ending_at_deadline():
    event = build_event(make())
    start = datetime.fromisoformat(event["start"]["dateTime"])
    end = datetime.fromisoformat(event["end"]["dateTime"])
    assert end - start == timedelta(hours=3)
    assert event["end"]["dateTime"] == "2026-11-22T23:59:00+02:00"
    assert event["colorId"] == OPEN_COLOR
    private = event["extendedProperties"]["private"]
    assert private == {"taskKey": make().key, "course": "Intro to Testing", "title": "Homework 3"}


def test_new_assignment_is_created():
    actions = plan_changes([make()], [], NOW)
    assert [a.kind for a in actions] == ["create"]


def test_existing_key_is_not_created_again():
    assert plan_changes([make()], [as_existing(make())], NOW) == []


def test_duplicate_cards_in_one_scrape_create_one_event():
    actions = plan_changes([make(), make()], [], NOW)
    assert len(actions) == 1


def test_legacy_event_without_key_counts_as_existing():
    legacy = {
        "id": "old",
        "summary": "Homework 3",
        "location": "Intro to Testing",
        "end": {"dateTime": "2026-11-22T23:59:00+02:00"},
    }
    assert plan_changes([make()], [legacy], NOW) == []


def test_missing_assignment_is_marked_submitted():
    actions = plan_changes([], [as_existing(make())], NOW)
    assert [a.kind for a in actions] == ["mark_submitted"]
    body = actions[0].body
    assert body["summary"].startswith(SUBMITTED_PREFIX)
    assert body["colorId"] == SUBMITTED_COLOR
    private = body["extendedProperties"]["private"]
    assert private["status"] == "submitted" and private["course"] == "Intro to Testing"


def test_no_submitted_marks_when_sync_is_off():
    assert plan_changes([], [as_existing(make())], NOW, sync_submitted=False) == []


def test_past_events_are_left_alone():
    past = make(day=19)
    assert plan_changes([], [as_existing(past)], NOW) == []


def test_submitted_assignment_that_returns_is_reopened():
    actions = plan_changes([make()], [as_existing(make(), status="submitted")], NOW)
    assert [a.kind for a in actions] == ["reopen"]
    assert actions[0].body["summary"] == "Intro to Testing – Homework 3"
    assert actions[0].body["colorId"] == OPEN_COLOR


def test_course_name_with_dash_does_not_break_matching():
    a = Assignment("Econ – Part B", "Ex 5", make().deadline)
    assert plan_changes([a], [as_existing(a)], NOW) == []


def test_unreadable_card_is_counted_not_fatal():
    html = (
        '<div id="action_div"><span>only</span></div><div id="action_div">'
        "<span>d</span><span>T</span><span>C</span><span>22-11-26, 23:59</span></div>"
    )
    cards = BeautifulSoup(html, "html.parser").find_all("div")
    result = read_assignments(cards)
    assert result.failed_cards == 1
    assert len(result.assignments) == 1
