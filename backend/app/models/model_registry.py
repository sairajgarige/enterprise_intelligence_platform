"""Model registry ORM model for versioned ML/DL model lifecycle governance."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import JSONType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.prediction import Prediction
    from app.models.user import User


class ModelRegistryEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Registered ML/DL model version with dataset lineage, metrics, and stage."""

    __tablename__ = "model_registry"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", "version", name="uq_model_org_name_version"),
        CheckConstraint(
            "stage IN ('development', 'staging', 'production', 'archived')",
            name="valid_model_stage",
        ),
        Index("ix_model_registry_org_stage", "organization_id", "stage"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    task_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    framework: Mapped[str] = mapped_column(String(80), nullable=False)
    stage: Mapped[str] = mapped_column(
        String(32),
        default="development",
        nullable=False,
        index=True,
    )
    artifact_uri: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    mlflow_run_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    dataset_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dataset_license: Mapped[str | None] = mapped_column(String(120), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="registered_models")
    created_by: Mapped[User | None] = relationship(back_populates="registered_models")
    predictions: Mapped[list[Prediction]] = relationship(back_populates="model")
