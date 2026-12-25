"""Add customer_tickets table for NLP customer intelligence.

Revision ID: 20261225_0004
Revises: 20261225_0003
Create Date: 2026-12-25
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261225_0004"
down_revision: str | None = "20261225_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "customer_tickets",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("submitted_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("subject", sa.String(length=300), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("channel", sa.String(length=40), nullable=False),
        sa.Column("ticket_type", sa.String(length=40), nullable=False),
        sa.Column("predicted_sentiment", sa.String(length=32), nullable=True),
        sa.Column("sentiment_confidence", sa.Float(), nullable=True),
        sa.Column("predicted_category", sa.String(length=80), nullable=True),
        sa.Column("category_confidence", sa.Float(), nullable=True),
        sa.Column("predicted_priority", sa.String(length=20), nullable=True),
        sa.Column("priority_confidence", sa.Float(), nullable=True),
        sa.Column("predicted_intent", sa.String(length=100), nullable=True),
        sa.Column("intent_confidence", sa.Float(), nullable=True),
        sa.Column("topic_label", sa.String(length=120), nullable=True),
        sa.Column("topic_keywords", JSON_TYPE, nullable=False),
        sa.Column("entities_json", JSON_TYPE, nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("nlp_model_version", sa.String(length=40), nullable=True),
        sa.Column("confirmed_priority", sa.String(length=20), nullable=True),
        sa.Column("confirmed_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "predicted_priority IS NULL OR predicted_priority IN ('low', 'medium', 'high')",
            name="ck_customer_tickets_valid_predicted_priority",
        ),
        sa.CheckConstraint(
            "confirmed_priority IS NULL OR confirmed_priority IN ('low', 'medium', 'high')",
            name="ck_customer_tickets_valid_confirmed_priority",
        ),
        sa.ForeignKeyConstraint(
            ["confirmed_by_id"],
            ["users.id"],
            name="fk_customer_tickets_confirmed_by_id_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_customer_tickets_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["submitted_by_id"],
            ["users.id"],
            name="fk_customer_tickets_submitted_by_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_customer_tickets"),
    )
    op.create_index("ix_customer_tickets_created_at", "customer_tickets", ["created_at"])
    op.create_index("ix_customer_tickets_org_category", "customer_tickets", ["organization_id", "predicted_category"])
    op.create_index("ix_customer_tickets_org_created", "customer_tickets", ["organization_id", "created_at"])
    op.create_index("ix_customer_tickets_organization_id", "customer_tickets", ["organization_id"])
    op.create_index("ix_customer_tickets_predicted_category", "customer_tickets", ["predicted_category"])
    op.create_index("ix_customer_tickets_predicted_priority", "customer_tickets", ["predicted_priority"])
    op.create_index("ix_customer_tickets_predicted_sentiment", "customer_tickets", ["predicted_sentiment"])


def downgrade() -> None:
    op.drop_table("customer_tickets")
