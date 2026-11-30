"""Generate entitlements.csv: one row per group membership.

Reads employees.csv, so run employees.py first.
Every employee starts with only the group for their own department.
Planted problems are added by a later script.
"""

import csv
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
EMPLOYEES_FILE = DATA_DIR / "employees.csv"
OUTPUT_FILE = DATA_DIR / "entitlements.csv"

DEPARTMENT_GROUPS = {
    "Engineering": "grp-engineering",
    "Sales and Customer Success": "grp-sales-cs",
    "Data and Analytics": "grp-data-analytics",
    "Product and Design": "grp-product-design",
    "Finance": "grp-finance",
    "Customer Support": "grp-support",
    "IT and Platform": "grp-it-platform",
    "Legal, Compliance and HR": "grp-legal-hr",
    "Security": "grp-security",
    "Executives": "grp-executives",
}


def read_employees():
    """Return the employee rows as a list of dictionaries."""
    with EMPLOYEES_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def build_entitlements(employees):
    """Return one membership row per employee for their department group."""
    rows = []
    for person in employees:
        rows.append(
            {
                "employee_id": person["employee_id"],
                "email": person["email"],
                "group": DEPARTMENT_GROUPS[person["department"]],
                "granted_date": person["hire_date"],
                "last_used_date": "",
            }
        )
    return rows


def write_csv(rows):
    """Save the memberships to entitlements.csv."""
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    memberships = build_entitlements(read_employees())
    write_csv(memberships)
    print(f"Wrote {len(memberships)} memberships to {OUTPUT_FILE}")
