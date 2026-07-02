import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Must be set before any src.db module is imported anywhere in the test
# session, since the SQLAlchemy engine is created at import time.
_TEST_DB_PATH = Path(__file__).resolve().parent / "test_orders.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"

import pytest
import pandas as pd


@pytest.fixture(autouse=True)
def _clean_test_db():
    """Reset the test database before every test so runs are isolated."""
    from src.db.database import init_db, engine, Base
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield


@pytest.fixture
def sample_normalized_df():
    """A small, hand-crafted DataFrame with known-good and known-bad rows,
    already normalized (as if it came out of transform.normalize_orders)."""
    return pd.DataFrame([
        {  # valid
            "order_id": "LEG-100001", "customer_email": "alice@example.com",
            "order_date": "2026-01-15", "amount": 49.99, "currency": "USD",
            "status": "completed", "country": "US", "quantity": 2,
            "source_system": "legacy_csv", "raw_id": "r1",
            "ingested_at": "2026-01-01T00:00:00+00:00",
        },
        {  # missing email
            "order_id": "LEG-100002", "customer_email": None,
            "order_date": "2026-01-16", "amount": 19.99, "currency": "EUR",
            "status": "pending", "country": "GB", "quantity": 1,
            "source_system": "legacy_csv", "raw_id": "r2",
            "ingested_at": "2026-01-01T00:00:01+00:00",
        },
        {  # bad date (None after failed normalization)
            "order_id": "LEG-100003", "customer_email": "bob@example.com",
            "order_date": None, "amount": 29.99, "currency": "GBP",
            "status": "completed", "country": "GB", "quantity": 3,
            "source_system": "legacy_csv", "raw_id": "r3",
            "ingested_at": "2026-01-01T00:00:02+00:00",
        },
        {  # negative amount
            "order_id": "LEG-100004", "customer_email": "carol@example.com",
            "order_date": "2026-01-17", "amount": -15.0, "currency": "USD",
            "status": "refunded", "country": "US", "quantity": 1,
            "source_system": "legacy_csv", "raw_id": "r4",
            "ingested_at": "2026-01-01T00:00:03+00:00",
        },
        {  # bad currency
            "order_id": "LEG-100005", "customer_email": "dave@example.com",
            "order_date": "2026-01-18", "amount": 10.0, "currency": "ZZZ",
            "status": "completed", "country": "US", "quantity": 1,
            "source_system": "legacy_csv", "raw_id": "r5",
            "ingested_at": "2026-01-01T00:00:04+00:00",
        },
        {  # bad status
            "order_id": "LEG-100006", "customer_email": "erin@example.com",
            "order_date": "2026-01-19", "amount": 10.0, "currency": "USD",
            "status": "unknown", "country": "US", "quantity": 1,
            "source_system": "legacy_csv", "raw_id": "r6",
            "ingested_at": "2026-01-01T00:00:05+00:00",
        },
        {  # bad country (not 2-letter)
            "order_id": "LEG-100007", "customer_email": "frank@example.com",
            "order_date": "2026-01-20", "amount": 10.0, "currency": "USD",
            "status": "completed", "country": "United States", "quantity": 1,
            "source_system": "legacy_csv", "raw_id": "r7",
            "ingested_at": "2026-01-01T00:00:06+00:00",
        },
        {  # bad quantity (zero)
            "order_id": "LEG-100008", "customer_email": "grace@example.com",
            "order_date": "2026-01-21", "amount": 10.0, "currency": "USD",
            "status": "completed", "country": "US", "quantity": 0,
            "source_system": "legacy_csv", "raw_id": "r8",
            "ingested_at": "2026-01-01T00:00:07+00:00",
        },
        {  # duplicate of LEG-100001, ingested later, same source
            "order_id": "LEG-100001", "customer_email": "alice@example.com",
            "order_date": "2026-01-15", "amount": 49.99, "currency": "USD",
            "status": "completed", "country": "US", "quantity": 2,
            "source_system": "api_feed", "raw_id": "r9",
            "ingested_at": "2026-01-01T00:00:08+00:00",
        },
    ])
