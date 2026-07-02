"""Source readers. Each reader tags records with their originating system so
downstream steps (dedup, reporting) can reason about provenance."""
import json
import uuid
from datetime import datetime, timezone

import pandas as pd


def load_csv_orders(path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df["source_system"] = "legacy_csv"
    return df


def load_json_orders(path) -> pd.DataFrame:
    with open(path) as f:
        records = json.load(f)
    df = pd.DataFrame(records, dtype=str).fillna("")
    df["source_system"] = "api_feed"
    return df


def load_raw_orders(csv_path, json_path) -> pd.DataFrame:
    """Combine both sources into a single raw DataFrame with ingestion
    metadata (raw_id for traceability, ingested_at timestamp)."""
    csv_df = load_csv_orders(csv_path)
    json_df = load_json_orders(json_path)
    combined = pd.concat([csv_df, json_df], ignore_index=True)
    combined["raw_id"] = [str(uuid.uuid4()) for _ in range(len(combined))]
    combined["ingested_at"] = datetime.now(timezone.utc).isoformat()
    return combined
