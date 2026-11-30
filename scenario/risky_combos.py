"""Plant risky-combination (toxic pair) problems.

Run order: employees.py, entitlements.py, hr_events.py, contractors.py,
movers.py, stale_admin.py, then this file.
Two people hold an admin group that clashes with their department
(problems). Two people hold the admin group that matches their job (clean).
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
from stale_admin import ADMIN_GROUP as NONPROD_ADMIN_GROUP

SEED = 20261130
PROBLEM_TYPE = "risky_combination"
SECURITY_ADMIN_GROUP = "grp-security-admin"
IT_ADMIN_GROUP = "grp-it-admin"
RISKY_ASSIGNMENTS = [
    ("Engineering", SECURITY_ADMIN_GROUP, "Engineering plus Security admin"),
    ("Finance", IT_ADMIN_GROUP, "Finance plus IT admin"),
]
CLEAN_ASSIGNMENTS = [
    ("Security", SECURITY_ADMIN_GROUP),
    ("IT and Platform", IT_ADMIN_GROUP),
]
RECENT_START = date(2026, 11, 1)
RECENT_END = date(2026, 11, 24)


def make_row(person, group, rng):
    """Build one recently used admin row, granted after the hire date."""
    last_used = random_date_between(RECENT_START, RECENT_END, rng)
    return make_admin_row(person, group, last_used, rng)


def plant_risky_combinations():
    """Run the whole job: new admin rows and answer key entries."""
    rng = random.Random(SEED)
    employees = read_csv(EMPLOYEES_FILE)
    memberships = read_csv(ENTITLEMENTS_FILE)

    excluded_ids = {row["employee_id"] for row in read_csv(HR_EVENTS_FILE)}
    excluded_ids |= {
        person["employee_id"]
        for person in employees
        if person["employment_type"] == "contractor"
    }
    excluded_ids |= {
        row["employee_id"]
        for row in memberships
        if row["group"] == NONPROD_ADMIN_GROUP
    }

    own_groups = {SECURITY_ADMIN_GROUP, IT_ADMIN_GROUP}
    rows = [row for row in memberships if row["group"] not in own_groups]

    risky_people = []
    risky_rows = []
    for department, group, label in RISKY_ASSIGNMENTS:
        pool = [
            person
            for person in employees
            if person["department"] == department
            and person["employee_id"] not in excluded_ids
        ]
        person = rng.choice(pool)
        risky_people.append((person, group, label))
        risky_rows.append(make_row(person, group, rng))

    clean_rows = []
    for department, group in CLEAN_ASSIGNMENTS:
        pool = [
            person
            for person in employees
            if person["department"] == department
            and person["employee_id"] not in excluded_ids
        ]
        clean_rows.append(make_row(rng.choice(pool), group, rng))

    rows.extend(risky_rows + clean_rows)
    write_csv(ENTITLEMENTS_FILE, rows, list(memberships[0].keys()))

    problems = []
    for number, (person, group, label) in enumerate(risky_people, start=1):
        problems.append(
            {
                "problem_id": f"RSK{number:02d}",
                "type": PROBLEM_TYPE,
                "employee_id": person["employee_id"],
                "email": person["email"],
                "group": group,
                "evidence": (
                    f"Toxic pair on the separation-of-duties list: {label}. "
                    f"{person['department']} member holds {group}"
                ),
            }
        )
    update_answer_key(PROBLEM_TYPE, problems)
    return risky_rows + clean_rows, problems


if __name__ == "__main__":
    all_rows, planted = plant_risky_combinations()
    print(f"Wrote {len(all_rows)} admin grants")
    print(f"Planted problems (toxic pairs): {len(planted)}")
