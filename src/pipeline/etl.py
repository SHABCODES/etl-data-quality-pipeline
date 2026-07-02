"""Core ETL orchestration: extract -> normalize -> validate -> dedupe -> load.

This module is orchestration-tool-agnostic on purpose — flows/prefect_flow.py
wraps these same functions as Prefect tasks, but the logic here has no
dependency on Prefect and can be run, tested, or reused standalone.
"""
import json
import uuid
from datetime import datetime, timezone

from src.ingestion.readers import load_raw_orders
from src.transform.normalize import normalize_orders
from src.validation.validator import validate_orders, deduplicate_orders
from src.db.database import get_session, init_db
from src.db.repository import OrderRepository, QuarantineRepository, PipelineRunRepository

ORDER_COLUMNS = ["order_id", "customer_email", "order_date", "amount",
                  "currency", "status", "country", "quantity", "source_system"]


def extract(csv_path, json_path):
    return load_raw_orders(csv_path, json_path)


def transform(raw_df):
    return normalize_orders(raw_df)


def validate(normalized_df):
    valid_df, invalid_df = validate_orders(normalized_df)
    deduped_df, dup_df = deduplicate_orders(valid_df)
    return deduped_df, invalid_df, dup_df


def load(deduped_df, invalid_df, dup_df, run_id):
    init_db()
    session = get_session()
    try:
        order_records = deduped_df[ORDER_COLUMNS].to_dict(orient="records")
        OrderRepository.bulk_upsert(session, order_records)

        quarantine_records = []
        for src_df, default_reason in [(invalid_df, None), (dup_df, None)]:
            for _, row in src_df.iterrows():
                quarantine_records.append({
                    "raw_id": row.get("raw_id", str(uuid.uuid4())),
                    "order_id": row.get("order_id"),
                    "source_system": row.get("source_system"),
                    "failure_reasons": row.get("failure_reasons", default_reason or "unknown"),
                    "raw_payload": json.dumps(
                        {k: (None if pd_isna(v) else v) for k, v in row.to_dict().items()},
                        default=str,
                    ),
                    "pipeline_run_id": run_id,
                })
        QuarantineRepository.bulk_insert(session, quarantine_records)
        return len(order_records), len(quarantine_records)
    finally:
        session.close()


def pd_isna(v):
    try:
        import pandas as pd
        return pd.isna(v)
    except (TypeError, ValueError):
        return False


def run_pipeline(csv_path, json_path):
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    raw_df = extract(csv_path, json_path)
    normalized_df = transform(raw_df)
    deduped_df, invalid_df, dup_df = validate(normalized_df)
    valid_count, invalid_count = load(deduped_df, invalid_df, dup_df, run_id)

    finished_at = datetime.now(timezone.utc)
    source_breakdown = raw_df["source_system"].value_counts().to_dict()

    session = get_session()
    try:
        PipelineRunRepository.create(session, {
            "run_id": run_id,
            "started_at": started_at,
            "finished_at": finished_at,
            "total_records": len(raw_df),
            "valid_count": valid_count,
            "invalid_count": len(invalid_df),
            "duplicate_count": len(dup_df),
            "source_breakdown": source_breakdown,
        })
    finally:
        session.close()

    return {
        "run_id": run_id,
        "total_records": len(raw_df),
        "valid_count": valid_count,
        "invalid_count": len(invalid_df),
        "duplicate_count": len(dup_df),
        "pass_rate": round(valid_count / len(raw_df), 4) if len(raw_df) else 0,
        "duration_seconds": (finished_at - started_at).total_seconds(),
    }
