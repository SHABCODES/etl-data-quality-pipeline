"""Generates a human-readable data quality report from pipeline run history
and quarantined records — the "reporting engine" layer on top of the raw
pipeline, analogous to the internal reporting tools referenced in the job
description this project was built to demonstrate readiness for.
"""
from src.db.database import get_session
from src.db.repository import PipelineRunRepository, QuarantineRepository


def generate_report() -> str:
    session = get_session()
    try:
        runs = PipelineRunRepository.all_runs(session)
        reason_counts = QuarantineRepository.reason_breakdown(session)
    finally:
        session.close()

    if not runs:
        return "No pipeline runs recorded yet. Run `python scripts/run_pipeline.py` first."

    lines = ["# Data Quality Report", ""]
    lines.append(f"Runs recorded: {len(runs)}")
    lines.append("")
    lines.append("## Run History")
    lines.append("")
    lines.append("| Run | Total | Valid | Invalid | Duplicates | Pass Rate |")
    lines.append("|---|---|---|---|---|---|")
    for run in runs:
        pass_rate = run.valid_count / run.total_records if run.total_records else 0
        lines.append(
            f"| {run.run_id[:8]} | {run.total_records} | {run.valid_count} | "
            f"{run.invalid_count} | {run.duplicate_count} | {pass_rate:.1%} |"
        )

    latest = runs[-1]
    latest_pass_rate = latest.valid_count / latest.total_records if latest.total_records else 0
    lines.append("")
    lines.append("## Latest Run Summary")
    lines.append("")
    lines.append(f"- **Total records processed:** {latest.total_records}")
    lines.append(f"- **Loaded as valid:** {latest.valid_count} ({latest_pass_rate:.1%})")
    lines.append(f"- **Quarantined (failed validation):** {latest.invalid_count}")
    lines.append(f"- **Quarantined (duplicates):** {latest.duplicate_count}")

    lines.append("")
    lines.append("## Failure Reason Breakdown (all runs)")
    lines.append("")
    if reason_counts:
        lines.append("| Reason | Count |")
        lines.append("|---|---|")
        for reason, count in sorted(reason_counts.items(), key=lambda kv: -kv[1]):
            lines.append(f"| {reason} | {count} |")
    else:
        lines.append("No quarantined records.")

    return "\n".join(lines)


if __name__ == "__main__":
    print(generate_report())
