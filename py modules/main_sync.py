"""Sync TAU Moodle Assignments into Google Calendar. This is the program's entry point."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

from google_auth import get_calendar_service
from moodle_login import get_tasks, login, make_driver
from parse_to_assignments import Assignment, ParseError, card_lines, parse_assignment

log = logging.getLogger("tasks_to_calendar")

PROJECT_DIR = Path(__file__).resolve().parents[1]  # the project root, one level above this folder
LOG_FILE = PROJECT_DIR / "run_log.txt"
REQUIRED_SETTINGS = ("uni_username", "uni_ID", "uni_password", "myCalendar_ID")

EVENT_LENGTH = timedelta(hours=3)
SUBMITTED_PREFIX = "✅ "
SUBMITTED_COLOR = "8"
OPEN_COLOR = "6"


class ConfigError(RuntimeError):
    """A setting in .env is missing."""


@dataclass(frozen=True)
class Settings:
    """Values read from .env."""

    username: str
    student_id: str
    password: str
    calendar_id: str


@dataclass
class Action:
    """One Calendar change: "create", "mark_submitted" or "reopen"."""

    kind: str
    body: dict
    event_id: str | None = None
    summary: str = ""


@dataclass
class ScrapeResult:
    """Assignments read from Moodle, plus how many cards could not be read."""

    assignments: list[Assignment] = field(default_factory=list)
    failed_cards: int = 0


def load_settings() -> Settings:
    """Read .env and fail with one message that lists every missing value."""
    load_dotenv(PROJECT_DIR / ".env")
    values = {name: os.environ.get(name, "").strip() for name in REQUIRED_SETTINGS}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise ConfigError(f"Missing from .env: {', '.join(missing)}")
    return Settings(
        username=values["uni_username"],
        student_id=values["uni_ID"],
        password=values["uni_password"],
        calendar_id=values["myCalendar_ID"],
    )


def build_event(assignment: Assignment) -> dict:
    """Return the Calendar Event body: a 3-hour block ending at the Deadline."""
    return {
        "summary": f"{assignment.course} – {assignment.title}",
        "location": assignment.course,
        "colorId": OPEN_COLOR,
        "start": {"dateTime": (assignment.deadline - EVENT_LENGTH).isoformat()},
        "end": {"dateTime": assignment.deadline.isoformat()},
        "extendedProperties": {
            "private": {
                "taskKey": assignment.key,
                "course": assignment.course,
                "title": assignment.title,
            }
        },
    }


def read_assignments(cards: list) -> ScrapeResult:
    """Parse every card. A card that can't be read is logged and skipped."""
    result = ScrapeResult()
    for card in cards:
        lines = card_lines(card)
        log.debug("Card lines: %s", lines)
        try:
            assignment = parse_assignment(lines)
        except ParseError as error:
            log.warning("Skipping an Assignment card: %s", error)
            result.failed_cards += 1
            continue
        log.debug("Parsed: %s", assignment)
        result.assignments.append(assignment)
    return result


def private_props(event: dict) -> dict:
    """Return the event's private extended properties (empty if none)."""
    return event.get("extendedProperties", {}).get("private", {})


def event_end(event: dict) -> datetime | None:
    """Return when a timed event ends, or None for all-day events."""
    end = event.get("end", {}).get("dateTime")
    return datetime.fromisoformat(end) if end else None


def is_legacy_match(event: dict, assignment: Assignment) -> bool:
    """Events made before Assignment Keys existed: summary=title, location=course."""
    return (
        not private_props(event).get("taskKey")
        and event.get("summary") == assignment.title
        and event.get("location") == assignment.course
    )


def plan_changes(
    assignments: list[Assignment],
    existing: list[dict],
    now: datetime,
    sync_submitted: bool = True,
) -> list[Action]:
    """Decide which Calendar Events to create, mark Submitted, or reopen.

    Only Assignment Keys are compared, never titles. When sync_submitted is
    False (some cards couldn't be read) nothing is marked Submitted.
    """
    known_keys = {private_props(e).get("taskKey") for e in existing} - {None}
    actions: list[Action] = []

    for assignment in assignments:
        if assignment.key in known_keys:
            continue
        if any(is_legacy_match(event, assignment) for event in existing):
            continue
        body = build_event(assignment)
        actions.append(Action("create", body, summary=body["summary"]))
        known_keys.add(assignment.key)

    if not sync_submitted:
        return actions

    scraped_keys = {assignment.key for assignment in assignments}
    for event in existing:
        private = private_props(event)
        key = private.get("taskKey")
        end = event_end(event)
        if not key or end is None or end <= now:
            continue
        summary = event.get("summary", "")
        submitted = private.get("status") == "submitted"
        if key not in scraped_keys and not submitted:
            body = {
                "summary": SUBMITTED_PREFIX + summary,
                "colorId": SUBMITTED_COLOR,
                "extendedProperties": {"private": {**private, "status": "submitted"}},
            }
            actions.append(Action("mark_submitted", body, event["id"], summary))
        elif key in scraped_keys and submitted:
            body = {
                "summary": summary.removeprefix(SUBMITTED_PREFIX),
                "colorId": OPEN_COLOR,
                "extendedProperties": {"private": {**private, "status": "open"}},
            }
            actions.append(Action("reopen", body, event["id"], body["summary"]))
    return actions


def fetch_events(service, calendar_id: str, time_min: datetime) -> list[dict]:
    """Return every event ending after time_min, following all result pages."""
    events: list[dict] = []
    page_token = None
    while True:
        response = (
            service.events()
            .list(
                calendarId=calendar_id,
                timeMin=time_min.isoformat(),
                singleEvents=True,
                pageToken=page_token,
            )
            .execute()
        )
        events.extend(response.get("items", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            return events


def apply_changes(service, calendar_id: str, actions: list[Action], dry_run: bool) -> None:
    """Send the planned changes to Google Calendar, or only log them in dry-run mode."""
    for action in actions:
        if dry_run:
            log.info("[dry-run] would %s: %s", action.kind.replace("_", " "), action.summary)
            continue
        events = service.events()
        if action.kind == "create":
            created = events.insert(calendarId=calendar_id, body=action.body).execute()
            log.info("Event created: %s (%s)", action.summary, created.get("htmlLink"))
        else:
            events.patch(
                calendarId=calendar_id, eventId=action.event_id, body=action.body
            ).execute()
            log.info("Event %s: %s", action.kind.replace("_", " "), action.summary)


def scrape_moodle(settings: Settings, headless: bool) -> ScrapeResult:
    """Log in to Moodle, read the cards, and always close Firefox."""
    driver = make_driver(headless)
    try:
        login(driver, settings.username, settings.student_id, settings.password)
        cards = get_tasks(driver)
    finally:
        driver.quit()
    return read_assignments(cards)


def run(args: argparse.Namespace) -> None:
    """Do one full sync."""
    settings = load_settings()
    # Background (--log) runs must never open a browser sign-in.
    service = get_calendar_service(interactive=not args.log)
    result = scrape_moodle(settings, headless=args.headless)

    now = datetime.now().astimezone()
    starts = [a.deadline - EVENT_LENGTH for a in result.assignments]
    time_min = min([now, *starts]) - timedelta(days=1)
    existing = fetch_events(service, settings.calendar_id, time_min)

    sync = result.failed_cards == 0
    if not sync:
        log.warning("%d card(s) unreadable: not marking anything Submitted", result.failed_cards)
    actions = plan_changes(result.assignments, existing, now, sync_submitted=sync)
    if not actions:
        log.info("Calendar already up to date")
    apply_changes(service, settings.calendar_id, actions, dry_run=args.dry_run)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Read the command-line flags."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true", help="run Firefox without a window")
    parser.add_argument("--log", action="store_true", help=f"write output to {LOG_FILE.name}")
    parser.add_argument(
        "--dry-run", action="store_true", help="show Calendar changes without making them"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="also log card details")
    return parser.parse_args(argv)


def setup_logging(to_file: bool, verbose: bool) -> None:
    """Log to run_log.txt (UTF-8) or to the console."""
    if not to_file and hasattr(sys.stderr, "reconfigure"):
        # The Windows console defaults to cp1252, which can't print Hebrew or "✅".
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    handler = (
        logging.FileHandler(LOG_FILE, encoding="utf-8") if to_file else logging.StreamHandler()
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%d/%m %H:%M"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    log.setLevel(logging.DEBUG if verbose else logging.INFO)


def main(argv: list[str] | None = None) -> int:
    """Run the program and return its exit code."""
    args = parse_args(argv)
    setup_logging(to_file=args.log, verbose=args.verbose)
    log.info("==== run started%s", " (dry run)" if args.dry_run else "")
    try:
        run(args)
    except ConfigError as error:
        log.error("%s", error)
        return 1
    except Exception:
        log.exception("Run failed")
        return 1
    log.info("Run finished")
    return 0


if __name__ == "__main__":
    sys.exit(main())
