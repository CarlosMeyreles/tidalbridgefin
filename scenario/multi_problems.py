"""Plant two multi-problem people on top of the single-problem baseline.

Run order: employees.py, entitlements.py, hr_events.py, contractors.py,
movers.py, stale_admin.py, risky_combos.py, then this file. Run it last.
The two people are looked up from answer_key.json, so this file follows
whatever the earlier scripts planted.
  DEP02 person also gets a stale nonprod admin grant (new problem ADM03).
  MOV02 person also gets the security admin group (new problem RSK03).
"""

import json
import random
from datetime import date

from grant_dates import make_admin_row, random_date_between
from hr_events import (
    ANSWER_KEY_FILE,
    EMPLOYEES_FILE,
    ENTITLEMENTS_FILE,
    read_csv,
    write_csv,
)
from risky_combos import SECURITY_ADMIN_GROUP
from stale_admin import (
    ADMIN_GROUP as NONPROD_ADMIN_GROUP,
    STALE_LAST_USED_END,
    STALE_LAST_USED_START,
)

SEED = 20261202
REVIEW_DATE = date(2026, 11, 25)
RECENT_START = date(2026, 11, 1)
RECENT_END = date(2026, 11, 24)
NEW_IDS = {"ADM03", "RSK03"}


def find_problem(problems, problem_id):
    """Return the answer key entry with this ID, or stop with a clear message."""
    for problem in problems:
        if problem["problem_id"] == problem_id:
            return problem
    raise SystemExit(f"{problem_id} not found. Run the earlier scripts first.")


def plant_multi_problems():
    """Run the whole job: two extra admin rows and two new answer key entries."""
    rng = random.Random(SEED)
    employees = {row["employee_id"]: row for row in read_csv(EMPLOYEES_FILE)}
    memberships = read_csv(ENTITLEMENTS_FILE)
    key = json.loads(ANSWER_KEY_FILE.read_text(encoding="utf-8"))
    base = [p for p in key["problems"] if p["problem_id"] not in NEW_IDS]

    leaver_problem = find_problem(base, "DEP02")
    mover_problem = find_problem(base, "MOV02")
    if mover_problem["group"] != "grp-engineering":
        raise SystemExit("MOV02 old group is not grp-engineering. Rerun the chain.")

    leaver = employees[leaver_problem["employee_id"]]
    mover = employees[mover_problem["employee_id"]]

    stale_last_used = random_date_between(
        STALE_LAST_USED_START, STALE_LAST_USED_END, rng
    )
    if date.fromisoformat(leaver["hire_date"]) > stale_last_used:
        raise SystemExit("Leaver was hired after the stale date. Change the seed.")
    stale_row = make_admin_row(leaver, NONPROD_ADMIN_GROUP, stale_last_used, rng)

    recent_last_used = random_date_between(RECENT_START, RECENT_END, rng)
    security_row = make_admin_row(
        mover, SECURITY_ADMIN_GROUP, recent_last_used, rng
    )

    new_pairs = {
        (stale_row["employee_id"], stale_row["group"]),
        (security_row["employee_id"], security_row["group"]),
    }
    rows = [
        row
        for row in memberships
        if (row["employee_id"], row["group"]) not in new_pairs
    ]
    rows.extend([stale_row, security_row])
    write_csv(ENTITLEMENTS_FILE, rows, list(memberships[0].keys()))

    new_problems = [
        {
            "problem_id": "ADM03",
            "type": "stale_admin_grant",
            "employee_id": leaver["employee_id"],
            "email": leaver["email"],
            "group": NONPROD_ADMIN_GROUP,
            "evidence": (
                f"Admin group last used {stale_row['last_used_date']}, "
                f"over 180 days before {REVIEW_DATE.isoformat()}, "
                f"and {leaver['department']} has no admin need. "
                f"Same person as {leaver_problem['problem_id']}"
            ),
        },
        {
            "problem_id": "RSK03",
            "type": "risky_combination",
            "employee_id": mover["employee_id"],
            "email": mover["email"],
            "group": SECURITY_ADMIN_GROUP,
            "evidence": (
                "Toxic pair on the separation-of-duties list: Engineering plus "
                f"Security admin. Leftover membership in {mover_problem['group']} "
                f"plus {SECURITY_ADMIN_GROUP}. "
                f"Same person as {mover_problem['problem_id']}"
            ),
        },
    ]
    key["problems"] = base + new_problems
    ANSWER_KEY_FILE.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    return new_problems, len(key["problems"])


if __name__ == "__main__":
    planted, total = plant_multi_problems()
    print(f"Planted extra problems: {len(planted)}")
    print(f"Answer key now holds {total} problems")
