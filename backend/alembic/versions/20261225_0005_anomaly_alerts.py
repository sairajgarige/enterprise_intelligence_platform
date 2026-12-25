"""Add anomaly_alerts table for Phase 6 anomaly detection and alert investigation.

Revision ID: 20261225_0005
Revises: 20261225_0004
Create Date: 2026-12-25
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261225_0005"
down_revision: str | None = "20261225_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "anomaly_alerts",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("metric_name", sa.String(length=120), nullable=False),
        sa.Column("algorithm", sa.String(length=80), nullable=False),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observed_value", sa.Float(), nullable=False),
        sa.Column("expected_baseline", sa.Float(), nullable=False),
        sa.Column("expected_low", sa.Float(), nullable=False),
        sa.Column("expected_high", sa.Float(), nullable=False),
        sa.Column("anomaly_score", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("supporting_evidence", JSON_TYPE, nullable=False),
        sa.Column("investigation_notes", JSON_TYPE, nullable=False),
        sa.Column("acknowledged_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_anomaly_alerts_valid_anomaly_severity",
        ),
        sa.CheckConstraint(
            "status IN ('open', 'acknowledged', 'investigating', 'resolved', 'false_positive')",
            name="ck_anomaly_alerts_valid_alert_status",
        ),
        sa.ForeignKeyConstraint(
            ["acknowledged_by_id"],
            ["users.id"],
            name="fk_anomaly_alerts_acknowledged_by_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_anomaly_alerts_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by_id"],
            ["users.id"],
            name="fk_anomaly_alerts_resolved_by_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_anomaly_alerts"),
    )
    op.create_index("ix_anomaly_alerts_created_at", "anomaly_alerts", ["created_at"])
    op.create_index("ix_anomaly_alerts_event_timestamp", "anomaly_alerts", ["event_timestamp"])
    op.create_index("ix_anomaly_alerts_metric_name", "anomaly_alerts", ["metric_name"])
    op.create_index("ix_anomaly_alerts_org_severity", "anomaly_alerts", ["organization_id", "severity"])
    op.create_index("ix_anomaly_alerts_org_status", "anomaly_alerts", ["organization_id", "status"])
    op.create_index("ix_anomaly_alerts_organization_id", "anomaly_alerts", ["organization_id"])
    op.create_index("ix_anomaly_alerts_severity", "anomaly_alerts", ["severity"])
    op.create_index("ix_anomaly_alerts_status", "anomaly_alerts", ["status"])


def downgrade() -> None:
    op.drop_table("anomaly_alerts")
