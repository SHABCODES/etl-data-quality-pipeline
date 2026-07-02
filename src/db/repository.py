import json

from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from src.db.models import Order, QuarantineRecord, PipelineRun


class OrderRepository:
    @staticmethod
    def bulk_upsert(session, records: list[dict]):
        if not records:
            return 0
        stmt = sqlite_insert(Order).values(records)
        update_cols = {c.name: stmt.excluded[c.name] for c in Order.__table__.columns
                       if c.name != "order_id"}
        stmt = stmt.on_conflict_do_update(index_elements=["order_id"], set_=update_cols)
        session.execute(stmt)
        session.commit()
        return len(records)


class QuarantineRepository:
    @staticmethod
    def bulk_insert(session, records: list[dict]):
        if not records:
            return 0
        session.bulk_insert_mappings(QuarantineRecord, records)
        session.commit()
        return len(records)

    @staticmethod
    def reason_breakdown(session):
        """Returns counts of each distinct failure reason substring across
        all quarantined records — used by the quality report."""
        rows = session.query(QuarantineRecord.failure_reasons).all()
        counts: dict[str, int] = {}
        for (reasons,) in rows:
            for part in reasons.split(";"):
                key = part.strip().split(":")[0].strip()
                if key:
                    counts[key] = counts.get(key, 0) + 1
        return counts


class PipelineRunRepository:
    @staticmethod
    def create(session, run: dict):
        row = PipelineRun(
            run_id=run["run_id"],
            started_at=run["started_at"],
            finished_at=run["finished_at"],
            total_records=run["total_records"],
            valid_count=run["valid_count"],
            invalid_count=run["invalid_count"],
            duplicate_count=run["duplicate_count"],
            source_breakdown=json.dumps(run["source_breakdown"]),
        )
        session.add(row)
        session.commit()
        return row

    @staticmethod
    def all_runs(session):
        return session.query(PipelineRun).order_by(PipelineRun.started_at).all()
