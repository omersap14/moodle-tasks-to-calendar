"""Turn Moodle Assignment cards into plain data. No browser and no network here."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from bs4 import Tag

ISRAEL = ZoneInfo("Asia/Jerusalem")

# "עד: 22-11-26, 23:59" -> ("22-11-26", "23:59"). The comma is optional.
DEADLINE_PATTERN = re.compile(r"(\d{2}-\d{2}-\d{2}),?\s*(\d{2}:\d{2})")


class ParseError(ValueError):
    """An Assignment card could not be read."""


@dataclass(frozen=True)
class Assignment:
    """One Assignment as shown on the Moodle dashboard."""

    course: str
    title: str
    deadline: datetime

    @property
    def key(self) -> str:
        """Assignment Key stored on the Calendar Event: course|title|deadline."""
        return f"{self.course}|{self.title}|{self.deadline:%d-%m-%y %H:%M}"


def parse_deadline(text: str) -> datetime:
    """Read a Moodle Deadline such as "עד: 22-11-26, 23:59" as Israel time."""
    match = DEADLINE_PATTERN.search(text)
    if not match:
        raise ParseError(f"no Deadline found in {text!r}")
    date_part, time_part = match.groups()
    naive = datetime.strptime(f"{date_part} {time_part}", "%d-%m-%y %H:%M")
    return naive.replace(tzinfo=ISRAEL)


def card_lines(card: Tag) -> list[str]:
    """Return the visible text lines of one Assignment card."""
    return list(card.stripped_strings)


def parse_assignment(lines: list[str]) -> Assignment:
    """Build an Assignment from a card's text lines.

    Moodle shows: [date, Assignment Title, course, Deadline, status, ...].
    """
    if len(lines) < 4:
        raise ParseError(f"card has {len(lines)} lines, expected at least 4: {lines!r}")
    title, course = lines[1], lines[2]
    try:
        deadline = parse_deadline(lines[3])
    except ParseError as error:
        raise ParseError(f"{course} - {title}: {error}") from error
    return Assignment(course=course, title=title, deadline=deadline)
