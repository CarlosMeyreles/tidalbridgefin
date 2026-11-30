"""Generate audit_logs.jsonl with planted suspicious events.

All data is synthetic. A fixed seed makes the output identical every run.
Run last, after build_test_set.py. Needs answer_key.json for DEP01 and EXP01.
Ground truth goes in audit_key.json, separate from answer_key.json.
The log format is a simplified imitation of Cloud Audit Logs.
"""

import json
import random
from datetime import datetime, timedelta

from hr_events import ANSWER_KEY_FILE, EMPLOYEES_FILE, HR_EVENTS_FILE, read_csv

SEED = 20261204
DATA_DIR = ANSWER_KEY_FILE.parent
LOG_FILE = DATA_DIR / "audit_logs.jsonl"
AUDIT_KEY_FILE = DATA_DIR / "audit_key.json"

TOTAL_EVENTS = 20_000
CI_EVENTS = 400
CI_ACCOUNT = "tbf-ci-deployer@tbf-bootstrap-5316.iam.gserviceaccount.com"
START = datetime(2026, 8, 1)
END = datetime(2026, 11, 25)
LEAVER_EVENTS = 3
CONTRACTOR_EVENTS = 2

PROJECTS = {
    "common": "tbf-common-shared",
    "security": "tbf-security-logs",
    "nonprod": "tbf-nonprod-app",
    "prod": "tbf-prod-payments",
    "sandbox": "tbf-sandbox-lab",
}

COMPUTE_LIST = "v1.compute.instances.list"
COMPUTE_INSERT = "v1.compute.instances.insert"
BQ_JOB = "google.cloud.bigquery.v2.JobService.InsertJob"
READ_LOGS = "google.logging.v2.LoggingServiceV2.ListLogEntries"

# Normal activity per department: (method, folder, log_type).
# Humans only read in prod. Departments missing here have no cloud activity.
ACTIVITY = {
    "Engineering": [
        (COMPUTE_LIST, "nonprod", "DATA_ACCESS"),
        (COMPUTE_INSERT, "nonprod", "ADMIN_ACTIVITY"),
        ("storage.objects.get", "nonprod", "DATA_ACCESS"),
        (COMPUTE_INSERT, "sandbox", "ADMIN_ACTIVITY"),
        (COMPUTE_LIST, "prod", "DATA_ACCESS"),
    ],
    "Data and Analytics": [
        (BQ_JOB, "nonprod", "DATA_ACCESS"),
        (BQ_JOB, "prod", "DATA_ACCESS"),
        ("storage.objects.get", "nonprod", "DATA_ACCESS"),
    ],
    "IT and Platform": [
        ("SetIamPolicy", "common", "ADMIN_ACTIVITY"),
        ("v1.compute.firewalls.patch", "common", "ADMIN_ACTIVITY"),
        (COMPUTE_INSERT, "nonprod", "ADMIN_ACTIVITY"),
        (COMPUTE_LIST, "prod", "DATA_ACCESS"),
    ],
    "Security": [
        (READ_LOGS, "security", "DATA_ACCESS"),
        ("google.logging.v2.ConfigServiceV2.ListSinks", "security", "DATA_ACCESS"),
    ],
    "Legal, Compliance and HR": [
        (READ_LOGS, "security", "DATA_ACCESS"),
    ],
    "Product and Design": [
        (COMPUTE_LIST, "sandbox", "DATA_ACCESS"),
    ],
}

# Planted single events: (audit_id, type, department, method, folder, details, evidence)
SPECIALS = [
    (
        "AUD03",
        "open_firewall_rule",
        "Engineering",
        "v1.compute.firewalls.insert",
        "sandbox",
        {"rule": "allow-all-ingress", "source_ranges": ["0.0.0.0/0"]},
        "Sandbox firewall rule allows ingress from 0.0.0.0/0",
    ),
    (
        "AUD04",
        "disabled_log_sink",
        "IT and Platform",
        "google.logging.v2.ConfigServiceV2.UpdateSink",
        "sandbox",
        {"sink": "sandbox-audit-sink", "disabled": True},
        "Sandbox audit log sink was disabled",
    ),
    (
        "AUD05",
        "manual_prod_change",
        "Engineering",
        "v1.compute.instances.delete",
        "prod",
        {"instance": "payments-api-1"},
        "A human deleted a production instance by hand",
    ),
]


def random_time(rng):
    """Return a random moment in the window, mostly during working hours."""
    day = rng.randrange((END - START).days)
    hour = rng.randrange(8, 19) if rng.random() < 0.95 else rng.randrange(24)
    return START + timedelta(
        days=day, hours=hour, minutes=rng.randrange(60), seconds=rng.randrange(60)
    )


def make_event(when, principal, method, folder, log_type, rng,
               outcome="SUCCESS", details=None, tag=""):
    """Build one log record. The tag is internal and never written to the log."""
    return {
        "timestamp": when,
        "principal": principal,
        "method": method,
        "folder": folder,
        "project": PROJECTS[folder],
        "log_type": log_type,
        "outcome": outcome,
        "source_ip": f"203.0.113.{rng.randrange(1, 255)}",
        "details": details or {},
        "tag": tag,
    }


def build_windows(employees, leave_dates):
    """Return (start, end) for each person: hire date until leave or contract end."""
    windows = {}
    for person in employees:
        start = datetime.fromisoformat(person["hire_date"])
        end = END
        leave = leave_dates.get(person["employee_id"])
        if leave:
            end = min(end, datetime.fromisoformat(leave))
        if person["contract_end_date"]:
            end = min(end, datetime.fromisoformat(person["contract_end_date"]))
        windows[person["employee_id"]] = (start, end)
    return windows


def build_normal(count, staff, windows, rng):
    """Return count normal human events, only while the person is allowed to work."""
    events = []
    while len(events) < count:
        when = random_time(rng)
        person = rng.choice(staff)
        start, end = windows[person["employee_id"]]
        if not start <= when < end:
            continue
        method, folder, log_type = rng.choice(ACTIVITY[person["department"]])
        events.append(make_event(when, person["email"], method, folder, log_type, rng))
    return events


def build_ci_events(count, rng):
    """Return count production changes made by the CI robot account."""
    methods = ["v1.compute.instances.insert", "v1.compute.instances.patch"]
    return [
        make_event(random_time(rng), CI_ACCOUNT, rng.choice(methods),
                   "prod", "ADMIN_ACTIVITY", rng)
        for _ in range(count)
    ]


def plant_after_end(person, end_text, count, tag, rng):
    """Plant events that happen 2 to 14 days after the person's access should end."""
    options = ACTIVITY.get(person["department"])
    if not options:
        raise SystemExit(f"{person['employee_id']} has no activity profile.")
    end = datetime.fromisoformat(end_text)
    events = []
    for _ in range(count):
        when = end + timedelta(
            days=rng.randrange(2, 15), seconds=rng.randrange(8 * 3600, 18 * 3600)
        )
        method, folder, log_type = rng.choice(options)
        events.append(make_event(when, person["email"], method, folder,
                                 log_type, rng, tag=tag))
    return events


def plant_single(spec, employees, windows, excluded, rng):
    """Plant one suspicious event by a person who has no other planted problem."""
    audit_id, _, department, method, folder, details, _ = spec
    when = datetime(2026, 11, 3) + timedelta(
        days=rng.randrange(17), seconds=rng.randrange(8 * 3600, 18 * 3600)
    )
    pool = [
        person
        for person in employees
        if person["department"] == department
        and person["employee_id"] not in excluded
        and person["employment_type"] == "employee"
        and windows[person["employee_id"]][0] <= when < windows[person["employee_id"]][1]
    ]
    person = rng.choice(pool)
    log_type = "ADMIN_ACTIVITY"
    return make_event(when, person["email"], method, folder, log_type, rng,
                      details=details, tag=audit_id), person


def write_outputs(events, metas):
    """Save audit_logs.jsonl (one JSON object per line) and audit_key.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("w", encoding="utf-8") as file:
        for event in events:
            out = {key: value for key, value in event.items() if key != "tag"}
            out["timestamp"] = event["timestamp"].strftime("%Y-%m-%dT%H:%M:%SZ")
            file.write(json.dumps(out) + "\n")
    findings = []
    for audit_id, meta in sorted(metas.items()):
        entry = {"audit_id": audit_id}
        entry.update(meta)
        entry["log_ids"] = [e["log_id"] for e in events if e["tag"] == audit_id]
        findings.append(entry)
    AUDIT_KEY_FILE.write_text(
        json.dumps({"findings": findings}, indent=2) + "\n", encoding="utf-8"
    )


def generate():
    """Run the whole job and return (event count, planted event count)."""
    rng = random.Random(SEED)
    employees = read_csv(EMPLOYEES_FILE)
    by_id = {person["employee_id"]: person for person in employees}
    leave_dates = {
        row["employee_id"]: row["event_date"]
        for row in read_csv(HR_EVENTS_FILE)
        if row["event_type"] == "leave"
    }
    windows = build_windows(employees, leave_dates)
    key = json.loads(ANSWER_KEY_FILE.read_text(encoding="utf-8"))
    owner = {p["problem_id"]: p["employee_id"] for p in key["problems"]}
    excluded = set(owner.values())

    leaver = by_id[owner["DEP01"]]
    contractor = by_id[owner["EXP01"]]
    planted = plant_after_end(leaver, leave_dates[leaver["employee_id"]],
                              LEAVER_EVENTS, "AUD01", rng)
    planted += plant_after_end(contractor, contractor["contract_end_date"],
                               CONTRACTOR_EVENTS, "AUD02", rng)
    metas = {
        "AUD01": {
            "type": "departed_employee_activity",
            "principal": leaver["email"],
            "related_problem_id": "DEP01",
            "evidence": f"{LEAVER_EVENTS} events after the HR leave date {leave_dates[leaver['employee_id']]}",
        },
        "AUD02": {
            "type": "expired_contractor_activity",
            "principal": contractor["email"],
            "related_problem_id": "EXP01",
            "evidence": f"{CONTRACTOR_EVENTS} events after the contract end date {contractor['contract_end_date']}",
        },
    }
    for spec in SPECIALS:
        event, person = plant_single(spec, employees, windows, excluded, rng)
        excluded.add(person["employee_id"])
        planted.append(event)
        metas[spec[0]] = {
            "type": spec[1],
            "principal": person["email"],
            "related_problem_id": "",
            "evidence": spec[6],
        }

    staff = [p for p in employees if p["department"] in ACTIVITY]
    normal_count = TOTAL_EVENTS - len(planted) - CI_EVENTS
    events = build_normal(normal_count, staff, windows, rng)
    events += build_ci_events(CI_EVENTS, rng) + planted

    events.sort(key=lambda event: event["timestamp"])
    for number, event in enumerate(events, start=1):
        event["log_id"] = f"L{number:06d}"
    write_outputs(events, metas)
    return len(events), len(planted)


if __name__ == "__main__":
    total, planted_count = generate()
    print(f"Wrote {total} log events")
    print(f"Planted suspicious events: {planted_count}")
