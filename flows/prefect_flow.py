"""Prefect orchestration layer over the core ETL pipeline.

Wraps the same extract/transform/validate/load functions used by
scripts/run_pipeline.py as Prefect tasks, adding retries, logging, and a
task-level execution graph — without changing any pipeline logic. Runs
locally with Prefect's ephemeral local runner; no Prefect server required
for this demo.

Usage:
    python flows/prefect_flow.py
"""
import sys
import uuid
import json
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prefect import flow, task, get_run_logger

from src.config import RAW_DIR
from src.pipeline.etl import extract, transform, validate, load
from src.db.database import get_session
from src.db.repository import PipelineRunRepository


@task(retries=2, retry_delay_seconds=5, name="extract-orders")
def extract_task(csv_path, json_path):
    logger = get_run_logger()
    df = extract(csv_path, json_path)
    logger.info(f"Extracted {len(df)} raw records from 2 sources")
    return df


@task(name="normalize-orders")
def transform_task(raw_df):
    logger = get_run_logger()
    normalized = transform(raw_df)
    logger.info(f"Normalized {len(normalized)} records")
    return normalized


@task(name="validate-and-dedupe")
def validate_task(normalized_df):
    logger = get_run_logger()
    deduped_df, invalid_df, dup_df = validate(normalized_df)
    logger.info(
        f"Validation complete: {len(deduped_df)} valid, "
        f"{len(invalid_df)} invalid, {len(dup_df)} duplicates"
    )
    return deduped_df, invalid_df, dup_df


@task(retries=1, retry_delay_seconds=3, name="load-to-warehouse")
def load_task(deduped_df, invalid_df, dup_df, run_id):
    logger = get_run_logger()
    valid_count, invalid_count = load(deduped_df, invalid_df, dup_df, run_id)
    logger.info(f"Loaded {valid_count} orders, quarantined {invalid_count} records")
    return valid_count, invalid_count


@flow(name="orders-etl-quality-pipeline")
def orders_etl_flow(csv_path=None, json_path=None):
    logger = get_run_logger()
    csv_path = csv_path or RAW_DIR / "orders_legacy_export.csv"
    json_path = json_path or RAW_DIR / "orders_api_feed.json"

    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    raw_df = extract_task(csv_path, json_path)
    normalized_df = transform_task(raw_df)
    deduped_df, invalid_df, dup_df = validate_task(normalized_df)
    valid_count, invalid_count = load_task(deduped_df, invalid_df, dup_df, run_id)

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

    logger.info(f"Flow run {run_id} complete — pass rate "
                f"{valid_count / len(raw_df):.1%}")
    return run_id


if __name__ == "__main__":
    orders_etl_flow()
