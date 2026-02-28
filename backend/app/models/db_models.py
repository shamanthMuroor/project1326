"""
SQLAlchemy ORM models for persistent storage.
"""

from datetime import datetime

from sqlalchemy import String, Float, Integer, Boolean, DateTime, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DiagnosticEvent(Base):
    """Records each DTC detection event with AI analysis results."""
    __tablename__ = "diagnostic_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    dtc_code: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    subsystem: Mapped[str] = mapped_column(String(50), nullable=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    ai_confidence: Mapped[float] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)


class TelemetrySnapshot(Base):
    """Persisted telemetry snapshot — sampled at 1Hz for long-term storage."""
    __tablename__ = "telemetry_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    signals: Mapped[dict] = mapped_column(JSON, nullable=False)
    health_score: Mapped[int] = mapped_column(Integer, nullable=False)
    anomaly_flags: Mapped[list] = mapped_column(JSON, default=list)


class GeneratedReport(Base):
    """Stores generated maintenance reports."""
    __tablename__ = "generated_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    vehicle_id: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    report_json: Mapped[str] = mapped_column(Text, nullable=False)
