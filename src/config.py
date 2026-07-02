"""Central configuration for the ETL data-quality pipeline."""
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
QUARANTINE_DIR = DATA_DIR / "quarantine"
PROCESSED_DIR = DATA_DIR / "processed"

for d in (RAW_DIR, QUARANTINE_DIR, PROCESSED_DIR):
    d.mkdir(parents=True, exist_ok=True)

# SQLite by default for local/dev use. Swap for a Postgres URL in production —
# no application code changes required since we use SQLAlchemy Core/ORM only.
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{PROCESSED_DIR / 'orders.db'}")

ALLOWED_CURRENCIES = {"USD", "EUR", "GBP", "INR", "AUD", "SGD"}
ALLOWED_STATUSES = {"pending", "completed", "cancelled", "refunded"}

# Known messy-input variants we can confidently auto-correct during normalization.
# Anything not covered here is intentionally left as-is so validation catches it.
STATUS_TYPO_MAP = {
    "compelted": "completed",
    "complete": "completed",
    "cancled": "cancelled",
    "canceled": "cancelled",
    "pendin": "pending",
    "refund": "refunded",
    "refunde": "refunded",
}

CURRENCY_ALIASES = {
    "us dollar": "USD", "usd$": "USD", "$": "USD",
    "euro": "EUR", "eur€": "EUR", "€": "EUR",
    "gbp£": "GBP", "£": "GBP", "pound": "GBP",
    "inr₹": "INR", "₹": "INR", "rupee": "INR", "rupees": "INR",
    "aud$": "AUD", "sgd$": "SGD",
}

COUNTRY_NAME_TO_ISO2 = {
    "united states": "US", "usa": "US", "u.s.a.": "US", "united states of america": "US",
    "united kingdom": "GB", "uk": "GB", "great britain": "GB",
    "india": "IN", "bharat": "IN",
    "australia": "AU",
    "singapore": "SG",
    "germany": "DE", "deutschland": "DE",
    "france": "FR",
}
