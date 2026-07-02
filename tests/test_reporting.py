from pathlib import Path

from src.pipeline.etl import run_pipeline
from src.reporting.quality_report import generate_report

FIXTURE_DIR = Path(__file__).resolve().parent / "data"


def test_report_reflects_pipeline_run():
    run_pipeline(FIXTURE_DIR / "fixture_legacy.csv", FIXTURE_DIR / "fixture_api.json")
    report = generate_report()

    assert "Data Quality Report" in report
    assert "Total records processed:** 6" in report
    assert "Loaded as valid:** 2" in report


def test_report_includes_failure_reason_breakdown():
    run_pipeline(FIXTURE_DIR / "fixture_legacy.csv", FIXTURE_DIR / "fixture_api.json")
    report = generate_report()

    assert "customer_email" in report
    assert "order_date" in report
    assert "currency" in report


def test_report_with_no_runs():
    report = generate_report()
    assert "No pipeline runs recorded" in report
