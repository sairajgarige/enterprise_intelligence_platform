"""AnomalyEvent & Alert investigation ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import JSONType, TimestampMixin, UUIDPrimaryKeyMixin


class AnomalyAlert(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted operational anomaly alert with full investigation lifecycle tracking."""

    __tablename__ = "anomaly_alerts"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="valid_anomaly_severity",
        ),
        CheckConstraint(
            "status IN ('open', 'acknowledged', 'investigating', 'resolved', 'false_positive')",
            name="valid_alert_status",
        ),
        Index("ix_anomaly_alerts_org_status", "organization_id", "status"),
        Index("ix_anomaly_alerts_org_severity", "organization_id", "severity"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    metric_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    expected_baseline: Mapped[float] = mapped_column(Float, nullable=False)
    expected_low: Mapped[float] = mapped_column(Float, nullable=False)
    expected_high: Mapped[float] = mapped_column(Float, nullable=False)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False, index=True)
    supporting_evidence: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    investigation_notes: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)
    acknowledged_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
