"""CustomerTicket ORM model separating predicted NLP priority from confirmed business priority."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import JSONType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organization import Organization


class CustomerTicket(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted customer support ticket enriched with genuine NLP predictions."""

    __tablename__ = "customer_tickets"
    __table_args__ = (
        CheckConstraint(
            "predicted_priority IS NULL OR predicted_priority IN ('low', 'medium', 'high')",
            name="valid_predicted_priority",
        ),
        CheckConstraint(
            "confirmed_priority IS NULL OR confirmed_priority IN ('low', 'medium', 'high')",
            name="valid_confirmed_priority",
        ),
        Index("ix_customer_tickets_org_created", "organization_id", "created_at"),
        Index("ix_customer_tickets_org_category", "organization_id", "predicted_category"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    submitted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    subject: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str] = mapped_column(String(40), default="web", nullable=False)
    ticket_type: Mapped[str] = mapped_column(String(40), default="Incident", nullable=False)

    # Model-predicted NLP attributes (explicitly separate from confirmed business fields).
    predicted_sentiment: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    sentiment_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    predicted_category: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    category_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    predicted_priority: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    priority_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    predicted_intent: Mapped[str | None] = mapped_column(String(100), nullable=True)
    intent_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    topic_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    topic_keywords: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    entities_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    nlp_model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)

    # Human-confirmed business priority (overrides triage without mutating predicted_priority).
    confirmed_priority: Mapped[str | None] = mapped_column(String(20), nullable=True)
    confirmed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[Organization] = relationship()
