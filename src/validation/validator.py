"""Runs the order schema against a normalized DataFrame and splits it into
valid and invalid (quarantined) records, attaching a human-readable reason
to every rejected row.
"""
import pandas as pd
import pandera.pandas as pa

from src.validation.schemas import order_schema

REQUIRED_COLUMNS = ["order_id", "customer_email", "order_date", "amount",
                    "currency", "status", "country", "quantity"]


def _prepare_types(df: pd.DataFrame) -> pd.DataFrame:
    """Cast normalized columns into the dtypes the schema expects, without
    raising — malformed values become NaN/None and get caught by nullable
    checks rather than crashing the pipeline."""
    out = df.copy()
    for col in REQUIRED_COLUMNS:
        if col not in out.columns:
            out[col] = None
    out["amount"] = pd.to_numeric(out["amount"], errors="coerce")
    out["quantity"] = pd.to_numeric(out["quantity"], errors="coerce").astype("Int64")
    for col in ["order_id", "customer_email", "order_date", "currency", "status", "country"]:
        out[col] = out[col].where(out[col].notna(), None)
    return out


def validate_orders(df: pd.DataFrame):
    """Returns (valid_df, invalid_df) where invalid_df has an extra
    'failure_reasons' column describing every failed check per row."""
    prepared = _prepare_types(df)

    try:
        order_schema.validate(prepared, lazy=True)
        # Nothing failed.
        valid_df = prepared.copy()
        invalid_df = prepared.iloc[0:0].copy()
        invalid_df["failure_reasons"] = []
        return valid_df, invalid_df
    except pa.errors.SchemaErrors as err:
        failure_cases = err.failure_cases  # columns: index, column, check, failure_case

    reasons_by_index = {}
    for _, row in failure_cases.iterrows():
        idx = row["index"]
        col = row["column"]
        check = row["check"]
        reasons_by_index.setdefault(idx, []).append(f"{col}: {check}")

    invalid_indices = sorted(reasons_by_index.keys())
    invalid_df = prepared.loc[invalid_indices].copy()
    invalid_df["failure_reasons"] = [
        "; ".join(reasons_by_index[i]) for i in invalid_indices
    ]

    valid_df = prepared.drop(index=invalid_indices).copy()
    return valid_df, invalid_df


def deduplicate_orders(df: pd.DataFrame):
    """Among otherwise-valid records, the same order_id can legitimately
    appear from two source systems during a migration window. We keep the
    earliest-ingested record per order_id and quarantine the rest as
    duplicates (rather than silently overwriting, so nothing is lost)."""
    if df.empty:
        dup_df = df.copy()
        dup_df["failure_reasons"] = []
        return df, dup_df

    sorted_df = df.sort_values("ingested_at")
    is_dup = sorted_df.duplicated(subset="order_id", keep="first")

    dedup_df = sorted_df.loc[~is_dup].copy()
    dup_df = sorted_df.loc[is_dup].copy()
    dup_df["failure_reasons"] = "duplicate_order_id: same order_id seen in an earlier record"
    return dedup_df, dup_df
