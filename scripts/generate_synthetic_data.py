"""
Generates two deliberately messy, overlapping order datasets to simulate a
realistic multi-source ETL scenario:

  1. orders_legacy_export.csv  — an old on-prem system's CSV export
  2. orders_api_feed.json      — a newer API-based feed

The two sources use different field conventions and share a slice of
overlapping order_ids (simulating the same order appearing in both systems
during a migration window) so the pipeline has real deduplication work to do.

This is synthetic data with reproducible, seeded randomness (seed=42) — not
real customer data. Error injection rates are tracked and printed so the
"ground truth" is known and can be compared against what the validation
pipeline actually catches (see docs/data_generation.md).
"""
import csv
import json
import random
from datetime import datetime, timedelta

from faker import Faker

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import RAW_DIR

SEED = 42
N_LEGACY = 600
N_API = 500
OVERLAP = 60  # order_ids intentionally duplicated across both sources

random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

STATUSES_CLEAN = ["pending", "completed", "cancelled", "refunded"]
STATUSES_MESSY = ["compelted", "complete", "cancled", "canceled", "pendin", "COMPLETED", "Pending"]
CURRENCIES_CLEAN = ["USD", "EUR", "GBP", "INR", "AUD", "SGD"]
CURRENCIES_MESSY = ["usd", "Usd", "us dollar", "€", "£", "₹"]
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y", "%d/%m/%Y", "%B %d, %Y"]
COUNTRIES_CLEAN = ["US", "GB", "IN", "AU", "SG", "DE", "FR"]
COUNTRIES_MESSY = ["United States", "usa", "United Kingdom", "india", "Australia", ""]

injected = {
    "missing_email": 0, "bad_date": 0, "bad_amount": 0,
    "bad_currency": 0, "bad_status": 0, "bad_country": 0,
    "bad_quantity": 0, "duplicate_order_id": OVERLAP,
}


def random_order_id(i, prefix):
    return f"{prefix}-{100000 + i}"


def maybe_break_date(dt):
    if random.random() < 0.12:
        injected["bad_date"] += 1
        choice = random.random()
        if choice < 0.4:
            return "N/A"
        elif choice < 0.7:
            return "13/45/2025"  # nonsensical
        else:
            return ""
    fmt = random.choice(DATE_FORMATS)
    return dt.strftime(fmt)


def maybe_break_amount(amount):
    if random.random() < 0.08:
        injected["bad_amount"] += 1
        choice = random.random()
        if choice < 0.4:
            return "N/A"
        elif choice < 0.7:
            return "-15.00"  # negative, invalid for this schema's scope
        else:
            return ""
    # some legitimate formatting noise that normalization should handle
    if random.random() < 0.2:
        return f"${amount:,.2f}"
    return f"{amount:.2f}"


def maybe_break_currency():
    if random.random() < 0.05:
        injected["bad_currency"] += 1
        return random.choice(["XX", "ZZZ", ""])
    if random.random() < 0.15:
        return random.choice(CURRENCIES_MESSY)
    return random.choice(CURRENCIES_CLEAN)


def maybe_break_status():
    if random.random() < 0.04:
        injected["bad_status"] += 1
        return random.choice(["unknown", "wat", ""])
    if random.random() < 0.18:
        return random.choice(STATUSES_MESSY)
    return random.choice(STATUSES_CLEAN)


def maybe_break_country():
    if random.random() < 0.03:
        injected["bad_country"] += 1
        return ""
    if random.random() < 0.2:
        return random.choice(COUNTRIES_MESSY)
    return random.choice(COUNTRIES_CLEAN)


def maybe_break_quantity():
    if random.random() < 0.03:
        injected["bad_quantity"] += 1
        return random.choice([0, -2, "two"])
    return random.randint(1, 8)


def maybe_break_email():
    if random.random() < 0.1:
        injected["missing_email"] += 1
        return ""
    return fake.email()


def gen_record(i, prefix):
    dt = datetime(2026, 1, 1) + timedelta(days=random.randint(0, 150))
    amount = round(random.uniform(9.99, 899.99), 2)
    return {
        "order_id": random_order_id(i, prefix),
        "customer_email": maybe_break_email(),
        "order_date": maybe_break_date(dt),
        "amount": maybe_break_amount(amount),
        "currency": maybe_break_currency(),
        "status": maybe_break_status(),
        "country": maybe_break_country(),
        "product_sku": f"SKU-{random.randint(1000, 9999)}",
        "quantity": maybe_break_quantity(),
    }


def main():
    legacy_records = [gen_record(i, "LEG") for i in range(N_LEGACY)]
    api_records = [gen_record(i, "API") for i in range(N_API)]

    # Force real overlap: duplicate a slice of legacy order_ids into the API
    # feed (as if the same orders were re-synced by a newer system).
    for i in range(OVERLAP):
        dup = dict(legacy_records[i])
        dup["order_id"] = legacy_records[i]["order_id"]
        api_records.append(dup)

    random.shuffle(api_records)

    csv_path = RAW_DIR / "orders_legacy_export.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(legacy_records[0].keys()))
        writer.writeheader()
        writer.writerows(legacy_records)

    json_path = RAW_DIR / "orders_api_feed.json"
    with open(json_path, "w") as f:
        json.dump(api_records, f, indent=2)

    print(f"Wrote {len(legacy_records)} records to {csv_path}")
    print(f"Wrote {len(api_records)} records to {json_path}")
    print(f"Total raw records: {len(legacy_records) + len(api_records)}")
    print("Ground-truth injected issues (ground truth, not model-estimated):")
    for k, v in injected.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
