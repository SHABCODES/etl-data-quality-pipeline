"""Data quality contract for normalized order records, expressed as a
Pandera schema. This is the single source of truth for what "valid" means —
both the pipeline and the tests import from here, so the contract can't
silently drift between validation logic and test expectations.
"""
import pandera.pandas as pa
from pandera.pandas import Column, Check

from src.config import ALLOWED_CURRENCIES, ALLOWED_STATUSES

EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

order_schema = pa.DataFrameSchema(
    {
        "order_id": Column(str, nullable=False, checks=Check.str_length(min_value=1)),
        "customer_email": Column(str, nullable=False, checks=Check.str_matches(EMAIL_RE)),
        "order_date": Column(str, nullable=False),  # already ISO-normalized upstream
        "amount": Column(float, nullable=False, checks=Check.greater_than(0)),
        "currency": Column(str, nullable=False, checks=Check.isin(sorted(ALLOWED_CURRENCIES))),
        "status": Column(str, nullable=False, checks=Check.isin(sorted(ALLOWED_STATUSES))),
        "country": Column(str, nullable=False, checks=Check.str_length(2, 2)),
        "quantity": Column("Int64", nullable=False, checks=Check.greater_than(0)),
    },
    strict=False,
    coerce=False,
)
