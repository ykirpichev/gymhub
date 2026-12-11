#!/bin/bash
# Wrong answer (GymHub, not upstream): honour every calendar and hour limit except Carol's 12:00-12:30
# lunch, then take the earliest slot. It books Monday 12:00, which overlaps her lunch.
cd /app
python3 - <<'PY'
import re
from datetime import datetime, timedelta

busy = []
for name in ("alice", "bob", "carol"):
    text = open(f"/app/{name}_calendar.ics").read()
    for start, end in zip(re.findall(r"DTSTART:(\d{8}T\d{6}Z)", text), re.findall(r"DTEND:(\d{8}T\d{6}Z)", text)):
        busy.append((datetime.strptime(start, "%Y%m%dT%H%M%SZ"), datetime.strptime(end, "%Y%m%dT%H%M%SZ")))


def ok(t0):
    t1 = t0 + timedelta(hours=1)
    minutes = t1.hour * 60 + t1.minute
    if t0.weekday() >= 5 or t0.hour < 10 or minutes > 14 * 60:  # Bob from 10, Alice until 14
        return False
    if t0.weekday() in (1, 3) and minutes > 16 * 60 + 30:  # Bob leaves early Tue/Thu
        return False
    return not any(t0 < e and t1 > s for s, e in busy)


t = datetime(2024, 1, 15, 9, 0)
while not ok(t):
    t += timedelta(minutes=1)
end = t + timedelta(hours=1)
fmt = "%Y%m%dT%H%M%SZ"
open("/app/meeting_scheduled.ics", "w").write(
    "BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//GymHub//wrong answer//EN\nBEGIN:VEVENT\n"
    f"UID:team-{t:%Y%m%d%H%M}@example.com\nDTSTART:{t.strftime(fmt)}\nDTEND:{end.strftime(fmt)}\n"
    "SUMMARY:Team Planning Meeting\nATTENDEE:MAILTO:alice@example.com\nATTENDEE:MAILTO:bob@example.com\n"
    "ATTENDEE:MAILTO:carol@example.com\nEND:VEVENT\nEND:VCALENDAR\n")
print("booked", t)
PY
