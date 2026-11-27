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
Moodle's own identifier for an Assignment, stored on its Calendar Event to link the two. It stays the same when the Deadline moves or the Assignment Title changes.
_Avoid_: Task key, taskKey

**Submission Status**:
What the Assignment's own Moodle page says about whether it has been handed in.
_Avoid_: Status (on its own)

**Submitted**:
An Assignment whose Submission Status says it has been handed in. Disappearing from the dashboard alone does not make an Assignment Submitted.
_Avoid_: Done, completed, gone from Moodle
