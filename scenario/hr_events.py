"""Generate hr_events.csv with leavers, and plant departed-employee problems.

Run order: employees.py, entitlements.py, then this file.
Four employees leave. Two are clean (membership removed) and two are
planted problems (membership left in place). Problems go in answer_key.json.
"""

import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261126
DATA_DIR = Path(__file__).parent / "data"
EMPLOYEES_FILE = DATA_DIR / "employees.csv"
ENTITLEMENTS_FILE = DATA_DIR / "entitlements.csv"
HR_EVENTS_FILE = DATA_DIR / "hr_events.csv"
ANSWER_KEY_FILE = DATA_DIR / "answer_key.json"

PROBLEM_TYPE = "departed_employee"
LEAVER_COUNT = 4
PROBLEM_COUNT = 2
HIRED_BEFORE = "2025-12-31"
LEAVE_WINDOW_START = date(2026, 10, 1)
LEAVE_WINDOW_DAYS = 45
EVENT_FIELDS = [
    "event_id",
    "employee_id",
    "email",
    "event_type",
    "event_date",
    "from_department",
    "to_department",
]


def read_csv(path):
    """Return the rows of a CSV file as a list of dictionaries."""
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, fieldnames):
    """Save rows to a CSV file with a header line."""
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def pick_leavers(employees, rng):
    """Choose leavers: long-time staff only, and never the Executives."""
    eligible = [
        person
        for person in employees
        if person["hire_date"] <= HIRED_BEFORE
        and person["department"] != "Executives"
    ]
    return rng.sample(eligible, LEAVER_COUNT)


def build_leave_events(leavers, rng):
    """Make one leave event per leaver with a date inside the leave window."""
    events = []
    for index, person in enumerate(leavers, start=1):
        leave_date = LEAVE_WINDOW_START + timedelta(
            days=rng.randrange(LEAVE_WINDOW_DAYS)
        )
        events.append(
            {
                "event_id": f"H{index:03d}",
                "employee_id": person["employee_id"],
                "email": person["email"],
                "event_type": "leave",
                "event_date": leave_date.isoformat(),
                "from_department": person["department"],
                "to_department": "",
            }
        )
    return events


def update_answer_key(problem_type, new_problems):
    """Replace this problem type in answer_key.json, keeping other types."""
    problems = []
    if ANSWER_KEY_FILE.exists():
        existing = json.loads(ANSWER_KEY_FILE.read_text(encoding="utf-8"))
        problems = [p for p in existing["problems"] if p["type"] != problem_type]
    problems.extend(new_problems)
    ANSWER_KEY_FILE.write_text(
        json.dumps({"problems": problems}, indent=2) + "\n", encoding="utf-8"
    )


def plant_departed_employees():
    """Run the whole job: events, membership changes, and the answer key."""
    rng = random.Random(SEED)
    employees = read_csv(EMPLOYEES_FILE)
    memberships = read_csv(ENTITLEMENTS_FILE)

    leavers = pick_leavers(employees, rng)
    events = build_leave_events(leavers, rng)
    write_csv(HR_EVENTS_FILE, events, EVENT_FIELDS)

    problem_events = events[:PROBLEM_COUNT]
    clean_ids = {event["employee_id"] for event in events[PROBLEM_COUNT:]}

    kept = [row for row in memberships if row["employee_id"] not in clean_ids]
    write_csv(ENTITLEMENTS_FILE, kept, list(memberships[0].keys()))

    problems = []
    for number, event in enumerate(problem_events, start=1):
        group = next(
            row["group"]
            for row in memberships
            if row["employee_id"] == event["employee_id"]
        )
        problems.append(
            {
                "problem_id": f"DEP{number:02d}",
                "type": PROBLEM_TYPE,
                "employee_id": event["employee_id"],
                "email": event["email"],
                "group": group,
                "evidence": (
                    f"HR leave event dated {event['event_date']} "
                    f"but membership in {group} is still present"
                ),
            }
        )
    update_answer_key(PROBLEM_TYPE, problems)
    return events, clean_ids, problems


if __name__ == "__main__":
    all_events, clean, planted = plant_departed_employees()
    print(f"Wrote {len(all_events)} leave events")
    print(f"Clean leavers (membership removed): {len(clean)}")
    print(f"Planted problems (membership kept): {len(planted)}")
