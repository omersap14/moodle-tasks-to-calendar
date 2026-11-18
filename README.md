# TasksToCalendar

Automatically syncs Tel Aviv University Moodle assignment deadlines into Google Calendar.

## What it does
- Logs into TAU Moodle with Selenium (headless Firefox) and scrapes upcoming assignments with BeautifulSoup.
- Creates a Google Calendar event for each deadline (3-hour block ending at the due time) through the Google Calendar API (OAuth 2.0).
- Skips duplicates using a stable task key stored in the event's private properties.
- Marks assignments as submitted (✅, grey) when they disappear from Moodle, and reopens them if they come back.
- Runs unattended every day via Windows Task Scheduler (daily 08:00 + at logon), logging to `run_log.txt`.

## Tech
Python · Selenium · BeautifulSoup · Google Calendar API · OAuth 2.0 · Windows Task Scheduler

## Setup
1. Install Python 3.12 and Firefox.
2. Copy `.env.example` to `.env` and fill in your Moodle login and target calendar ID.
3. Create a Google Cloud OAuth "Desktop app" client, download it as `credentials.json` into this folder.
4. Run `setup.bat`: it creates a virtual environment, installs requirements, signs in to Google, does a test run and registers the daily task.

## Project structure
| File | Purpose |
|---|---|
| `data_scrape.py` | Moodle login and assignment scraping |
| `event_creator.py` | Parses tasks, creates/deduplicates events, syncs submitted status |
| `quickstart.py` | Google OAuth flow and Calendar service |
| `register_task.ps1`, `setup.bat`, `run_script.bat`, `update_task.bat` | Setup and scheduling |

<!-- Add a screenshot of the calendar here: ![Calendar](docs/screenshot.png) -->
