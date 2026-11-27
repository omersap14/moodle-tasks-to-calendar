import sys
import os
from datetime import datetime
from zoneinfo import ZoneInfo

# --log: write all output (incl. tracebacks) to run_log.txt; needed under pythonw, which has no console
if "--log" in sys.argv:
    log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_log.txt")
    sys.stdout = sys.stderr = open(log_path, "a", encoding="utf-8", buffering=1)
    print(f"==== {datetime.now():%a %d/%m/%Y %H:%M}")

from dotenv import load_dotenv
#check env vars exist
load_dotenv()
calendar_ID = os.environ.get("myCalendar_ID")
if not calendar_ID:
    print("myCalendar_ID missing from .env")
    sys.exit(1)

from data_scrape import get_tasks, driver
from datetime import datetime as dt, timedelta
from quickstart import main as get_calendar_service

def time_to_standard(date,time,delta=0):
    il = ZoneInfo("Asia/jerusalem")
    extract = dt.strptime(f"{date.strip()} {time.strip()}", "%d-%m-%y %H:%M")
    extract = extract + timedelta(hours=delta)
    add_tz = extract.replace(tzinfo=il)
    formatted = add_tz.isoformat()
    return formatted

def create_event(course_name,ex_num,date,time):
    start_time = time_to_standard(date,time,-3)
    end_time = time_to_standard(date,time)

    my_event = {
        "summary": f"{course_name} – {ex_num}",
        "location": course_name,
        "colorId": OPEN_COLOR,
        "start": {
            "dateTime": start_time
        },
        "end": {
            "dateTime": end_time
        },
        "extendedProperties": {
            "private": {"taskKey": f"{course_name}|{ex_num}|{date.strip()} {time.strip()}"}
        }
    }
    return my_event

def is_duplicate(event, existing):
    key = event["extendedProperties"]["private"]["taskKey"]
    course, ex_num = event["location"], event["summary"].split(" – ", 1)[1]
    for old in existing:
        if old.get("extendedProperties", {}).get("private", {}).get("taskKey") == key:
            return True
        # events created before taskKey existed: summary=ex_num, location=course
        if old.get("summary") == ex_num and old.get("location") == course:
            return True
    return False

def add_events_to_calendar(organized_events,ID):
    service = get_calendar_service()
    for event in organized_events:
        if is_duplicate(event, get_existing(service, ID, event)):
            print(f"event already exists: {event['summary']}")
            continue
        created = service.events().insert(calendarId=ID, body=event).execute()
        print('Event created: %s' % (created.get('htmlLink')))

def break_to_info(my_tasks):
    organized_events = []
    i=0
    for item in my_tasks:
        organized_tasks.append(list(item.stripped_strings))
        print("\n\n",organized_tasks[i])
        course_name = organized_tasks[i][2]
        date_time = organized_tasks[i][3].split(",")
        due_date_str = date_time[0].removeprefix("עד:").strip()
        due_time_str = date_time[1].removeprefix(":").strip()
        ex_num=organized_tasks[i][1]
        i=i+1
        print(f" course is: {course_name}\n due date is: {due_date_str}\n due time is: {due_time_str}\n excersize num is: {ex_num}\n")
        organized_events.append(create_event(course_name,ex_num, due_date_str, due_time_str))

    return organized_events

SUBMITTED_PREFIX = "✅ "
SUBMITTED_COLOR = "8"
OPEN_COLOR = "6"

def sync_submitted(calendar_id, scraped_keys):
    # Upcoming tracked events missing from Moodle are submitted; ones that reappear are reverted.
    service = get_calendar_service()
    now = dt.now().astimezone().isoformat()
    page_token = None
    while True:
        resp = service.events().list(
            calendarId=calendar_id,
            timeMin=now,
            singleEvents=True,
            pageToken=page_token,
            ).execute()
        for ev in resp.get("items", []):
            private = ev.get("extendedProperties", {}).get("private", {})
            key = private.get("taskKey")
            if not key:
                continue
            summary = ev.get("summary", "")
            submitted = private.get("status") == "submitted"
            if key not in scraped_keys and not submitted:
                body = {
                    "summary": SUBMITTED_PREFIX + summary,
                    "colorId": SUBMITTED_COLOR,
                    "extendedProperties": {"private": {"taskKey": key, "status": "submitted"}},
                }
                print(f"marked submitted: {summary}")
            elif key in scraped_keys and submitted:
                body = {
                    "summary": summary.removeprefix(SUBMITTED_PREFIX),
                    "colorId": OPEN_COLOR,
                    "extendedProperties": {"private": {"taskKey": key, "status": "open"}},
                }
                print(f"back on Moodle, reopened: {body['summary']}")
            else:
                continue
            service.events().patch(calendarId=calendar_id, eventId=ev["id"], body=body).execute()
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

def get_existing(service, calendar_id, event):
    # same deadline window -> candidates for duplicates
    found = service.events().list(
        calendarId=calendar_id,
        timeMin=event["start"]["dateTime"],
        timeMax=event["end"]["dateTime"],
        singleEvents=True,
        ).execute()
    return found.get("items", [])

def main():
    try:
        my_tasks = get_tasks()
        organized_events = break_to_info(my_tasks)
        add_events_to_calendar(organized_events,calendar_ID)
        sync_submitted(calendar_ID, {e["extendedProperties"]["private"]["taskKey"] for e in organized_events})
    finally:
        driver.quit()



if __name__ == "__main__":
    organized_tasks = []
    main()


