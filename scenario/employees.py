"""Generate employees.csv for the fictional company TidalBridgeFin.

All data is synthetic. A fixed seed makes the output identical every run.
"""

import csv
from datetime import date
from pathlib import Path

from faker import Faker

SEED = 20261125
DOMAIN = "tidalbridgefin.com"
OUTPUT_FILE = Path(__file__).parent / "data" / "employees.csv"

DEPARTMENTS = {
    "Engineering": 100,
    "Sales and Customer Success": 45,
    "Data and Analytics": 30,
    "Product and Design": 25,
    "Finance": 25,
    "Customer Support": 25,
    "IT and Platform": 20,
    "Legal, Compliance and HR": 15,
    "Security": 10,
    "Executives": 5,
}


def make_email(first_name, last_name, used_emails):
    """Build a unique email like ana.lopez@tidalbridgefin.com."""
    base = f"{first_name}.{last_name}".lower().replace("'", "").replace(" ", "")
    email = f"{base}@{DOMAIN}"
    counter = 2
    while email in used_emails:
        email = f"{base}{counter}@{DOMAIN}"
        counter += 1
    used_emails.add(email)
    return email


def build_employees():
    """Return a list of 300 employee records, one dictionary per person."""
    Faker.seed(SEED)
    fake = Faker("en_US")
    used_emails = set()
    employees = []
    number = 1
    for department, headcount in DEPARTMENTS.items():
        for _ in range(headcount):
            first_name = fake.first_name()
            last_name = fake.last_name()
            employees.append(
                {
                    "employee_id": f"E{number:04d}",
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": make_email(first_name, last_name, used_emails),
                    "department": department,
                    "hire_date": fake.date_between(
                        start_date=date(2018, 1, 1), end_date=date(2026, 9, 30)
                    ).isoformat(),
                    "status": "active",
                }
            )
            number += 1
    return employees


def write_csv(employees):
    """Save the records to employees.csv, creating the data folder if needed."""
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(employees[0].keys()))
        writer.writeheader()
        writer.writerows(employees)


if __name__ == "__main__":
    people = build_employees()
    write_csv(people)
    print(f"Wrote {len(people)} employees to {OUTPUT_FILE}")
