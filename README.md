# TasksToCalendar

<!-- After publishing, add the CI badge: ![tests](https://github.com/<user>/<repo>/actions/workflows/tests.yml/badge.svg) -->

Automatically syncs Tel Aviv University Moodle assignment deadlines into Google Calendar.

<!-- Screenshot of a calendar week (hide anything personal first): ![Calendar](docs/screenshot.png) -->

## What it does
- Logs in to TAU Moodle with Selenium (headless Firefox) and reads upcoming assignments with BeautifulSoup.
- Creates a Google Calendar event for each deadline (a 3-hour block ending at the due time, Israel time) through the Google Calendar API (OAuth 2.0).
- Skips duplicates using a key stored in each event's private properties.
- Marks assignments as submitted (✅, grey) when they disappear from Moodle, and reopens them if they come back. If any assignment can't be read, nothing is marked that day.
- Runs every day via Windows Task Scheduler (08:00 and at logon), logging to `run_log.txt`.

## Tech
Python 3.12 · Selenium · BeautifulSoup · Google Calendar API · OAuth 2.0 · pytest · GitHub Actions · Windows Task Scheduler

## Run it
```
python event_creator.py [--headless] [--dry-run] [--log] [--verbose]
```
`--dry-run` shows what would change in your calendar without changing it. Try it first. `python event_creator.py --help` lists all flags.

## Setup (Windows)
1. Install Python 3.12 and Firefox.
2. Copy `.env.example` to `.env` and fill in your Moodle username, ID number, password and calendar ID (see below).
3. Create Google credentials (see below) and save them as `credentials.json` in this folder.
4. Run `scripts\setup.bat`. It creates a virtual environment, installs requirements, signs in to Google, does a dry run and a real run, and registers the daily task.

Your credentials stay on your computer: `.env`, `credentials.json` and `token.json` are in `.gitignore` and are never committed.

Scheduling (`scripts\register_task.ps1`) is supported on Windows only. On macOS or Linux you can run `event_creator.py` by hand or from cron.

### Google credentials
1. Go to https://console.cloud.google.com/ and create or select a project.
2. APIs & Services → Library → enable **Google Calendar API**.
3. OAuth consent screen → User type **External** → fill in the app name and your email.
4. On the same screen, click **Publish app** so its status is **In production**. In "Testing" status, Google's sign-in expires after 7 days and the daily run stops.
5. Credentials → Create credentials → OAuth client ID → type **Desktop app**.
6. Download the JSON, rename it to `credentials.json`, and put it in this folder.

### Calendar ID
In Google Calendar, open the calendar's **Settings and sharing** → **Integrate calendar** → **Calendar ID**. Copy it into `myCalendar_ID` in `.env`. A dedicated calendar (for example "Moodle") keeps these events separate from your own.

## Troubleshooting
| Message in `run_log.txt` | Cause | Fix |
|---|---|---|
| `Could not get geckodriver online ... Using cached` | The laptop was offline when the run started. | Nothing: the cached driver is used. If no cached driver exists, connect and run once. |
| `Moodle login failed: check the values in .env` | Wrong username, ID or password, or TAU's login page changed. | Fix `.env`, then run `python event_creator.py --dry-run`. |
| `Moodle dashboard did not load` | Moodle was slow or down. | Nothing is changed that day. It runs again tomorrow. |
| `Google sign-in expired: run scripts\setup.bat to sign in again` | The Google token can no longer be refreshed (often the 7-day "Testing" limit). | Publish the consent screen (step 4 above), then run `python quickstart.py`. |
| `Missing from .env: ...` | A value in `.env` is empty. | Fill in the names listed. |
| `Skipping an Assignment card` | Moodle showed a card in an unexpected format. | The other assignments still sync. Run with `--verbose` and open an issue with the card's text. |

## Project structure
| Path | Purpose |
|---|---|
| `event_creator.py` | Entry point: flags, logging, and the calendar sync |
| `data_scrape.py` | Firefox, Moodle login, reading assignment cards |
| `parsing.py` | Turns card text into assignments (no browser, fully tested) |
| `quickstart.py` | Google sign-in and the Calendar service |
| `tests/` | pytest tests, run by GitHub Actions on every push |
| `scripts/` | Windows setup and scheduling |

## Development
```
pip install -r requirements.txt -r requirements-dev.txt
pytest
ruff check . && ruff format --check .
```

## License
MIT, see [LICENSE](LICENSE).
