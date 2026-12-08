from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, JSON, String, Text

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id = Column(Integer, primary_key=True)
    hostname = Column(String(255), nullable=False, index=True)
    captured_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    metrics = Column(JSON, nullable=False)


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id = Column(Integer, primary_key=True)
    hostname = Column(String(255), nullable=False, index=True)
    alert_name = Column(String(100), nullable=False, index=True)
    severity = Column(String(20), nullable=False)
    metric = Column(String(100), nullable=False)
    value = Column(Float, nullable=False)
    threshold = Column(Float, nullable=False)
    message = Column(Text, nullable=False)
    occurred_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)


class LogAnalysis(Base):
    __tablename__ = "log_analyses"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    source = Column(String(20), nullable=False)
    summary = Column(Text, nullable=False)
    likely_causes = Column(JSON, nullable=False)
    recommendations = Column(JSON, nullable=False)
    llm_suggestion = Column(Text, nullable=True)
