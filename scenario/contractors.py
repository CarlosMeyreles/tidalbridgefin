"""Plant expired-contractor problems.

Run order: employees.py, entitlements.py, hr_events.py, then this file.
Adds employment_type and contract_end_date columns to employees.csv.
Four people become contractors: two expired (problems), two current (clean).
"""

import random
from datetime import date, timedelta

from hr_events import (
    EMPLOYEES_FILE,
    ENTITLEMENTS_FILE,
    HR_EVENTS_FILE,
    read_csv,
    update_answer_key,
    write_csv,
)

SEED = 20261127
PROBLEM_TYPE = "expired_contractor"
EXPIRED_COUNT = 2
CURRENT_COUNT = 2
EXCLUDED_DEPARTMENTS = {"Executives", "Security"}
EXPIRED_WINDOW_START = date(2026, 9, 1)
EXPIRED_WINDOW_DAYS = 60
CURRENT_WINDOW_START = date(2027, 1, 15)
CURRENT_WINDOW_DAYS = 90


def pick_contractors(employees, leaver_ids, rng):
    """Choose contractors from people who are not leavers, Executives or Security."""
    eligible = [
        person
        for person in employees
        if person["department"] not in EXCLUDED_DEPARTMENTS
        and person["employee_id"] not in leaver_ids
    ]
    return rng.sample(eligible, EXPIRED_COUNT + CURRENT_COUNT)


def random_date(start, window_days, rng):
    """Return a date between start and start plus window_days."""
    return start + timedelta(days=rng.randrange(window_days))


def plant_expired_contractors():
    """Run the whole job: contractor columns, answer key entries."""
    rng = random.Random(SEED)
    employees = read_csv(EMPLOYEES_FILE)
    memberships = read_csv(ENTITLEMENTS_FILE)
    leaver_ids = {row["employee_id"] for row in read_csv(HR_EVENTS_FILE)}

    contractors = pick_contractors(employees, leaver_ids, rng)
    expired = contractors[:EXPIRED_COUNT]
    current = contractors[EXPIRED_COUNT:]

    end_dates = {}
    for person in expired:
        end_dates[person["employee_id"]] = random_date(
            EXPIRED_WINDOW_START, EXPIRED_WINDOW_DAYS, rng
        )
    for person in current:
        end_dates[person["employee_id"]] = random_date(
            CURRENT_WINDOW_START, CURRENT_WINDOW_DAYS, rng
        )

    for person in employees:
        end_date = end_dates.get(person["employee_id"])
        person["employment_type"] = "contractor" if end_date else "employee"
        person["contract_end_date"] = end_date.isoformat() if end_date else ""
    write_csv(EMPLOYEES_FILE, employees, list(employees[0].keys()))

    problems = []
    for number, person in enumerate(expired, start=1):
        group = next(
            row["group"]
            for row in memberships
            if row["employee_id"] == person["employee_id"]
        )
        end_date = end_dates[person["employee_id"]].isoformat()
        problems.append(
            {
                "problem_id": f"EXP{number:02d}",
                "type": PROBLEM_TYPE,
                "employee_id": person["employee_id"],
                "email": person["email"],
                "group": group,
                "evidence": (
                    f"Contractor with end date {end_date} "
                    f"is still active in {group}"
                ),
            }
        )
    update_answer_key(PROBLEM_TYPE, problems)
    return contractors, problems


if __name__ == "__main__":
    all_contractors, planted = plant_expired_contractors()
    print(f"Made {len(all_contractors)} contractors")
    print(f"Planted problems (expired, still active): {len(planted)}")
