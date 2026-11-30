"""Plant stale-admin-grant problems.

Run order: employees.py, entitlements.py, hr_events.py, contractors.py,
movers.py, then this file.
Four people get the nonprod admin group. Two are stale (unused for over a
year, department has no admin need) and two are clean (recently used,
IT and Platform, which needs admin in nonprod).
"""

import random
from datetime import date

from grant_dates import make_admin_row, random_date_between
from hr_events import (
    EMPLOYEES_FILE,
    ENTITLEMENTS_FILE,
    HR_EVENTS_FILE,
    read_csv,
    update_answer_key,
    write_csv,
)

SEED = 20261129
PROBLEM_TYPE = "stale_admin_grant"
ADMIN_GROUP = "grp-nonprod-admin"
STALE_COUNT = 2
CLEAN_COUNT = 2
STALE_DEPARTMENTS = {"Engineering", "Data and Analytics"}
CLEAN_DEPARTMENT = "IT and Platform"
REVIEW_DATE = date(2026, 11, 25)
STALE_HIRED_BEFORE = "2024-12-31"
STALE_LAST_USED_START = date(2025, 1, 1)
STALE_LAST_USED_END = date(2025, 9, 28)
RECENT_LAST_USED_START = date(2026, 11, 1)
RECENT_LAST_USED_END = date(2026, 11, 24)


def plant_stale_admin_grants():
    """Run the whole job: admin rows and answer key entries."""
    rng = random.Random(SEED)
    employees = read_csv(EMPLOYEES_FILE)
    memberships = read_csv(ENTITLEMENTS_FILE)

    excluded_ids = {row["employee_id"] for row in read_csv(HR_EVENTS_FILE)}
    excluded_ids |= {
        person["employee_id"]
        for person in employees
        if person["employment_type"] == "contractor"
    }

    stale_pool = [
        person
        for person in employees
        if person["department"] in STALE_DEPARTMENTS
        and person["employee_id"] not in excluded_ids
        and person["hire_date"] <= STALE_HIRED_BEFORE
    ]
    clean_pool = [
        person
        for person in employees
        if person["department"] == CLEAN_DEPARTMENT
        and person["employee_id"] not in excluded_ids
    ]
    stale_people = rng.sample(stale_pool, STALE_COUNT)
    clean_people = rng.sample(clean_pool, CLEAN_COUNT)

    rows = [row for row in memberships if row["group"] != ADMIN_GROUP]
    stale_rows = [
        make_admin_row(
            person,
            ADMIN_GROUP,
            random_date_between(STALE_LAST_USED_START, STALE_LAST_USED_END, rng),
            rng,
        )
        for person in stale_people
    ]
    clean_rows = [
        make_admin_row(
            person,
            ADMIN_GROUP,
            random_date_between(RECENT_LAST_USED_START, RECENT_LAST_USED_END, rng),
            rng,
        )
        for person in clean_people
    ]
    rows.extend(stale_rows + clean_rows)
    write_csv(ENTITLEMENTS_FILE, rows, list(memberships[0].keys()))

    problems = []
    for number, (person, row) in enumerate(zip(stale_people, stale_rows), start=1):
        problems.append(
            {
                "problem_id": f"ADM{number:02d}",
                "type": PROBLEM_TYPE,
                "employee_id": person["employee_id"],
                "email": person["email"],
                "group": ADMIN_GROUP,
                "evidence": (
                    f"Admin group last used {row['last_used_date']}, "
                    f"over 180 days before {REVIEW_DATE.isoformat()}, "
                    f"and {person['department']} has no admin need"
                ),
            }
        )
    update_answer_key(PROBLEM_TYPE, problems)
    return stale_rows + clean_rows, problems


if __name__ == "__main__":
    all_rows, planted = plant_stale_admin_grants()
    print(f"Wrote {len(all_rows)} admin grants")
    print(f"Planted problems (stale, no need): {len(planted)}")
