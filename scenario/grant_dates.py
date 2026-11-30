"""Shared helpers for admin grant rows, so dates always make sense.

Rule: a grant date falls between the hire date and the last-used date.
"""

from datetime import date, timedelta


def random_date_between(start, end, rng):
    """Return a random date from start to end, both included."""
    return start + timedelta(days=rng.randrange((end - start).days + 1))


def make_admin_row(person, group, last_used, rng):
    """Build one admin membership row with a grant date after the hire date."""
    hired = date.fromisoformat(person["hire_date"])
    granted = random_date_between(hired, last_used, rng)
    return {
        "employee_id": person["employee_id"],
        "email": person["email"],
        "group": group,
        "granted_date": granted.isoformat(),
        "last_used_date": last_used.isoformat(),
    }
