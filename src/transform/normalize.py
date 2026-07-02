"""Light-touch normalization.

Philosophy: normalize only what we can confidently and unambiguously fix
(date formats, currency symbols, known status typos, currency casing).
Anything genuinely invalid or ambiguous is deliberately left broken so the
validation layer catches it — normalization should never silently mask a
real data quality problem.
"""
import re
from dateutil import parser as date_parser

from src.config import STATUS_TYPO_MAP, CURRENCY_ALIASES, COUNTRY_NAME_TO_ISO2, ALLOWED_CURRENCIES

_AMOUNT_STRIP_RE = re.compile(r"[,$€£₹\s]")


def normalize_date(raw: str):
    if not raw or not raw.strip():
        return None
    try:
        dt = date_parser.parse(raw, dayfirst=False, fuzzy=False)
        return dt.date().isoformat()
    except (ValueError, OverflowError):
        return None


def normalize_amount(raw: str):
    if raw is None:
        return None
    cleaned = _AMOUNT_STRIP_RE.sub("", str(raw))
    if cleaned in ("", "N/A", "NA"):
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def normalize_currency(raw: str):
    if not raw:
        return None
    key = raw.strip().lower()
    if key in CURRENCY_ALIASES:
        return CURRENCY_ALIASES[key]
    upper = raw.strip().upper()
    if upper in ALLOWED_CURRENCIES:
        return upper
    return raw.strip()  # left as-is; validator will reject if not allowed


def normalize_status(raw: str):
    if not raw:
        return None
    key = raw.strip().lower()
    return STATUS_TYPO_MAP.get(key, key)


def normalize_country(raw: str):
    if not raw:
        return None
    key = raw.strip().lower()
    if key in COUNTRY_NAME_TO_ISO2:
        return COUNTRY_NAME_TO_ISO2[key]
    upper = raw.strip().upper()
    if len(upper) == 2:
        return upper
    return raw.strip()


def normalize_quantity(raw):
    try:
        val = int(str(raw).strip())
        return val
    except (ValueError, TypeError):
        return None


def normalize_orders(df):
    """Apply normalization column-by-column, keeping raw values alongside
    for audit purposes (columns prefixed with raw_)."""
    out = df.copy()
    out["order_date_raw"] = out["order_date"]
    out["order_date"] = out["order_date"].apply(normalize_date)

    out["amount_raw"] = out["amount"]
    out["amount"] = out["amount"].apply(normalize_amount)

    out["currency_raw"] = out["currency"]
    out["currency"] = out["currency"].apply(normalize_currency)

    out["status_raw"] = out["status"]
    out["status"] = out["status"].apply(normalize_status)

    out["country_raw"] = out["country"]
    out["country"] = out["country"].apply(normalize_country)

    out["quantity_raw"] = out["quantity"]
    out["quantity"] = out["quantity"].apply(normalize_quantity)

    out["customer_email"] = out["customer_email"].apply(
        lambda v: v.strip() if isinstance(v, str) and v.strip() else None
    )
    out["order_id"] = out["order_id"].apply(
        lambda v: v.strip() if isinstance(v, str) and v.strip() else None
    )
    return out
