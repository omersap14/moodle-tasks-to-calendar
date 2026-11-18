# TasksToCalendar

Mirrors a Tel Aviv University student's Moodle assignment deadlines into their Google Calendar, so every open Assignment shows up as a Calendar Event.

## Language

**Assignment**:
An item on the student's Moodle dashboard that must be handed in by a Deadline.
_Avoid_: Task, exercise, homework

**Assignment Title**:
The name Moodle gives an Assignment within its Course, such as "תרגיל 5".
_Avoid_: Exercise number, ex_num

**Deadline**:
The date and time by which an Assignment is due.
_Avoid_: Due date, due time (as separate terms)

**Calendar Event**:
The Google Calendar event that mirrors exactly one Assignment.
_Avoid_: Event (on its own), task event

**Assignment Key**:
The identifier that links a Calendar Event to its Assignment. It stays the same when the Deadline moves.
_Avoid_: Task key, taskKey
