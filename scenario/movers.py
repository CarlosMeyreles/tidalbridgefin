"""Plant mover-with-leftover-access problems.

Run order: employees.py, entitlements.py, hr_events.py, contractors.py,
then this file. To start fresh, rerun that whole chain first.
Four people change department. Two are clean (old group removed) and
two are planted problems (old group kept next to the new one).
"""

import random
from datetime import date, timedelta

from entitlements import DEPARTMENT_GROUPS
from hr_events import (
    EMPLOYEES_FILE,
    ENTITLEMENTS_FILE,
    EVENT_FIELDS,
    HR_EVENTS_FILE,
    read_csv,
    update_answer_key,
    write_csv,
)

SEED = 20261128
PROBLEM_TYPE = "mover_leftover_access"
MOVER_COUNT = 4
PROBLEM_COUNT = 2
EXCLUDED_SOURCE = {"Executives", "Security"}
EXCLUDED_DESTINATION = {"Executives", "Security"}
MOVE_WINDOW_START = date(2026, 10, 15)
MOVE_WINDOW_DAYS = 30


def pick_movers(employees, excluded_ids, rng):
    """Choose movers who are not leavers, contractors, Executives or Security."""
    eligible = [
        person
        for person in employees
        if person["department"] not in EXCLUDED_SOURCE
        and person["employee_id"] not in excluded_ids
    ]
    return rng.sample(eligible, MOVER_COUNT)


def pick_destination(current_department, rng):
    """Choose a different department that is not off limits."""
    choices = [
        name
        for name in DEPARTMENT_GROUPS
        if name != current_department and name not in EXCLUDED_DESTINATION
    ]
    return rng.choice(choices)


def plant_movers():
    """Run the whole job: events, department changes, memberships, answer key."""
    rng = random.Random(SEED)
    employees = read_csv(EMPLOYEES_FILE)
    memberships = read_csv(ENTITLEMENTS_FILE)
    old_events = read_csv(HR_EVENTS_FILE)

    excluded_ids = {event["employee_id"] for event in old_events}
    excluded_ids |= {
        person["employee_id"]
        for person in employees
        if person["employment_type"] == "contractor"
    }

    movers = pick_movers(employees, excluded_ids, rng)
    kept_events = [event for event in old_events if event["event_type"] != "move"]

    new_events = []
    moves = []
    for index, person in enumerate(movers, start=1):
        move_date = MOVE_WINDOW_START + timedelta(days=rng.randrange(MOVE_WINDOW_DAYS))
        old_department = person["department"]
        new_department = pick_destination(old_department, rng)
        moves.append(
            {
                "person": person,
                "old_group": DEPARTMENT_GROUPS[old_department],
                "new_group": DEPARTMENT_GROUPS[new_department],
                "move_date": move_date.isoformat(),
            }
        )
        new_events.append(
            {
                "event_id": f"M{index:03d}",
                "employee_id": person["employee_id"],
                "email": person["email"],
                "event_type": "move",
                "event_date": move_date.isoformat(),
                "from_department": old_department,
                "to_department": new_department,
            }
        )
        person["department"] = new_department
    write_csv(HR_EVENTS_FILE, kept_events + new_events, EVENT_FIELDS)
    write_csv(EMPLOYEES_FILE, employees, list(employees[0].keys()))

    clean_moves = moves[PROBLEM_COUNT:]
    problem_moves = moves[:PROBLEM_COUNT]
    remove_pairs = {
        (move["person"]["employee_id"], move["old_group"]) for move in clean_moves
    }
    rows = [
        row
        for row in memberships
        if (row["employee_id"], row["group"]) not in remove_pairs
    ]
    for move in moves:
        rows.append(
            {
                "employee_id": move["person"]["employee_id"],
                "email": move["person"]["email"],
                "group": move["new_group"],
                "granted_date": move["move_date"],
                "last_used_date": "",
            }
        )
    write_csv(ENTITLEMENTS_FILE, rows, list(memberships[0].keys()))

    problems = []
    for number, move in enumerate(problem_moves, start=1):
        person = move["person"]
        problems.append(
            {
                "problem_id": f"MOV{number:02d}",
                "type": PROBLEM_TYPE,
                "employee_id": person["employee_id"],
                "email": person["email"],
                "group": move["old_group"],
                "evidence": (
                    f"HR move event dated {move['move_date']} but membership "
                    f"in old group {move['old_group']} is still present"
                ),
            }
        )
    update_answer_key(PROBLEM_TYPE, problems)
    return moves, problems


if __name__ == "__main__":
    all_moves, planted = plant_movers()
    print(f"Wrote {len(all_moves)} move events")
    print(f"Planted problems (old group kept): {len(planted)}")
