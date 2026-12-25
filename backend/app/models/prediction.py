"""Prediction ORM model storing auditable ML inference outputs and explanations."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import JSONType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.model_registry import ModelRegistryEntry
    from app.models.organization import Organization
    from app.models.user import User


class Prediction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted inference record linked to a registered model version."""

    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)",
            name="valid_confidence_range",
        ),
        Index("ix_predictions_org_created", "organization_id", "created_at"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    requested_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    task_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    input_payload: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    output_payload: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    explanation: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    organization: Mapped[Organization] = relationship(back_populates="predictions")
    model: Mapped[ModelRegistryEntry | None] = relationship(back_populates="predictions")
    requested_by: Mapped[User | None] = relationship(back_populates="predictions")
