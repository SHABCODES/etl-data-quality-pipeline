from sqlalchemy import Column, String, Float, Integer, DateTime, Text
from sqlalchemy.sql import func

from src.db.database import Base


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(String, primary_key=True)
    customer_email = Column(String, nullable=False)
    order_date = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, nullable=False)
    status = Column(String, nullable=False)
    country = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    source_system = Column(String, nullable=False)
    loaded_at = Column(DateTime(timezone=True), server_default=func.now())


class QuarantineRecord(Base):
    __tablename__ = "quarantine_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    raw_id = Column(String, nullable=False)
    order_id = Column(String, nullable=True)
    source_system = Column(String, nullable=True)
    failure_reasons = Column(Text, nullable=False)
    raw_payload = Column(Text, nullable=False)  # JSON snapshot of the offending row
    pipeline_run_id = Column(String, nullable=False)
    quarantined_at = Column(DateTime(timezone=True), server_default=func.now())


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    run_id = Column(String, primary_key=True)
    started_at = Column(DateTime(timezone=True), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=False)
    total_records = Column(Integer, nullable=False)
    valid_count = Column(Integer, nullable=False)
    invalid_count = Column(Integer, nullable=False)
    duplicate_count = Column(Integer, nullable=False)
    source_breakdown = Column(Text, nullable=False)  # JSON string
