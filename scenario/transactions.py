"""Generate transactions.csv with planted fraud-like patterns.

All data is synthetic. A fixed seed makes the output identical every run.
Fraud ground truth goes in fraud_key.json, separate from answer_key.json.
"""

import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

SEED = 20261201
DATA_DIR = Path(__file__).parent / "data"
TRANSACTIONS_FILE = DATA_DIR / "transactions.csv"
FRAUD_KEY_FILE = DATA_DIR / "fraud_key.json"

TOTAL_TRANSACTIONS = 100_000
CUSTOMER_COUNT = 5_000
MERCHANT_COUNT = 200
START = datetime(2026, 8, 1)
DAYS = 110
CHANNELS = ["card_present", "online", "transfer"]
FIELDS = [
    "transaction_id",
    "timestamp",
    "customer_id",
    "merchant",
    "amount",
    "country",
    "channel",
]
PATTERNS = [
    ("card_testing", "25 tiny online purchases within about 10 minutes"),
    ("structuring", "6 transfers between 9,500 and 9,900 over about 3 days"),
    ("impossible_travel", "US purchase, then a large purchase abroad 30 minutes later"),
]


def random_time(rng):
    """Return a random moment inside the data window."""
    return START + timedelta(seconds=rng.randrange(DAYS * 86400))


def normal_amount(rng):
    """Return a typical purchase amount: mostly small, a few larger."""
    return min(max(round(rng.lognormvariate(3.5, 1.0), 2), 1.00), 2000.00)


def make_row(when, customer, merchant, amount, country, channel, pattern=""):
    """Build one transaction record. The pattern label is internal only."""
    return {
        "timestamp": when,
        "customer_id": customer,
        "merchant": merchant,
        "amount": amount,
        "country": country,
        "channel": channel,
        "pattern": pattern,
    }


def build_normal(count, merchants, rng):
    """Return count ordinary US transactions."""
    return [
        make_row(
            random_time(rng),
            f"C{rng.randrange(1, CUSTOMER_COUNT + 1):05d}",
            rng.choice(merchants),
            normal_amount(rng),
            "US",
            rng.choice(CHANNELS),
        )
        for _ in range(count)
    ]


def plant_card_testing(customer, merchants, rng):
    """25 tiny online purchases in a short burst."""
    start = random_time(rng)
    return [
        make_row(
            start + timedelta(seconds=24 * i + rng.randrange(20)),
            customer,
            rng.choice(merchants),
            round(rng.uniform(0.50, 2.00), 2),
            "US",
            "online",
            "card_testing",
        )
        for i in range(25)
    ]


def plant_structuring(customer, merchants, rng):
    """6 transfers just under 10,000."""
    start = random_time(rng)
    return [
        make_row(
            start + timedelta(hours=12 * i + rng.randrange(6)),
            customer,
            rng.choice(merchants),
            round(rng.uniform(9500, 9900), 2),
            "US",
            "transfer",
            "structuring",
        )
        for i in range(6)
    ]


def plant_impossible_travel(customer, merchants, rng):
    """A US purchase, then a large purchase in Romania 30 minutes later."""
    start = random_time(rng)
    return [
        make_row(
            start,
            customer,
            rng.choice(merchants),
            normal_amount(rng),
            "US",
            "card_present",
            "impossible_travel",
        ),
        make_row(
            start + timedelta(minutes=30),
            customer,
            rng.choice(merchants),
            round(rng.uniform(2500, 4500), 2),
            "RO",
            "card_present",
            "impossible_travel",
        ),
    ]


def build_fraud_key(rows):
    """List the planted transaction IDs for each pattern."""
    patterns = []
    for number, (pattern, evidence) in enumerate(PATTERNS, start=1):
        planted = [row for row in rows if row["pattern"] == pattern]
        patterns.append(
            {
                "pattern_id": f"FRD{number:02d}",
                "type": pattern,
                "customer_id": planted[0]["customer_id"],
                "transaction_ids": [row["transaction_id"] for row in planted],
                "evidence": evidence,
            }
        )
    return {"patterns": patterns}


def write_outputs(rows):
    """Save transactions.csv and fraud_key.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with TRANSACTIONS_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["timestamp"] = row["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            out["amount"] = f"{row['amount']:.2f}"
            writer.writerow(out)
    FRAUD_KEY_FILE.write_text(
        json.dumps(build_fraud_key(rows), indent=2) + "\n", encoding="utf-8"
    )


def generate():
    """Run the whole job and return all rows."""
    rng = random.Random(SEED)
    Faker.seed(SEED)
    fake = Faker("en_US")
    merchants = [fake.company() for _ in range(MERCHANT_COUNT)]

    picks = rng.sample(range(1, CUSTOMER_COUNT + 1), 3)
    customers = [f"C{number:05d}" for number in picks]
    planted = (
        plant_card_testing(customers[0], merchants, rng)
        + plant_structuring(customers[1], merchants, rng)
        + plant_impossible_travel(customers[2], merchants, rng)
    )
    normal = build_normal(TOTAL_TRANSACTIONS - len(planted), merchants, rng)

    rows = sorted(normal + planted, key=lambda row: row["timestamp"])
    for number, row in enumerate(rows, start=1):
        row["transaction_id"] = f"T{number:06d}"
    write_outputs(rows)
    return rows, len(planted)


if __name__ == "__main__":
    all_rows, planted_count = generate()
    print(f"Wrote {len(all_rows)} transactions")
    print(f"Planted fraud-like transactions: {planted_count}")
