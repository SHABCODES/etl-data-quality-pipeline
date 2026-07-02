from pathlib import Path

from src.pipeline.etl import run_pipeline
from src.db.database import get_session
from src.db.models import Order, QuarantineRecord, PipelineRun

FIXTURE_DIR = Path(__file__).resolve().parent / "data"


def test_pipeline_end_to_end_counts():
    result = run_pipeline(
        FIXTURE_DIR / "fixture_legacy.csv",
        FIXTURE_DIR / "fixture_api.json",
    )

    assert result["total_records"] == 6
    assert result["valid_count"] == 2       # LEG-1 (legacy) + API-1
    assert result["invalid_count"] == 3     # LEG-2, LEG-3, LEG-4
    assert result["duplicate_count"] == 1   # LEG-1 from api_feed
    assert result["valid_count"] + result["invalid_count"] + result["duplicate_count"] == 6


def test_pipeline_loads_valid_orders_into_db():
    run_pipeline(FIXTURE_DIR / "fixture_legacy.csv", FIXTURE_DIR / "fixture_api.json")

    session = get_session()
    try:
        order_ids = {o.order_id for o in session.query(Order).all()}
        assert order_ids == {"LEG-1", "API-1"}

        leg1 = session.query(Order).filter_by(order_id="LEG-1").one()
        assert leg1.source_system == "legacy_csv"  # earliest-ingested copy wins
    finally:
        session.close()


def test_pipeline_quarantines_invalid_and_duplicate_records():
    run_pipeline(FIXTURE_DIR / "fixture_legacy.csv", FIXTURE_DIR / "fixture_api.json")

    session = get_session()
    try:
        quarantined_ids = {q.order_id for q in session.query(QuarantineRecord).all()}
        assert quarantined_ids == {"LEG-2", "LEG-3", "LEG-4", "LEG-1"}
        assert session.query(QuarantineRecord).count() == 4
    finally:
        session.close()


def test_pipeline_records_run_metadata():
    result = run_pipeline(FIXTURE_DIR / "fixture_legacy.csv", FIXTURE_DIR / "fixture_api.json")

    session = get_session()
    try:
        run = session.query(PipelineRun).filter_by(run_id=result["run_id"]).one()
        assert run.total_records == 6
        assert run.valid_count == 2
    finally:
        session.close()


def test_pipeline_normalizes_messy_api_record():
    """API-1 arrives with $-prefixed amount, lowercase currency, typo'd
    status, and a full country name — all of which should be normalized
    and pass validation."""
    run_pipeline(FIXTURE_DIR / "fixture_legacy.csv", FIXTURE_DIR / "fixture_api.json")

    session = get_session()
    try:
        api1 = session.query(Order).filter_by(order_id="API-1").one()
        assert api1.amount == 59.99
        assert api1.currency == "USD"
        assert api1.status == "completed"
        assert api1.country == "US"
        assert api1.order_date == "2026-01-18"
    finally:
        session.close()
