"""Organization (tenant) ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import JSONType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.auth_tokens import OrganizationInvitation
    from app.models.conversation import Conversation
    from app.models.document import Document
    from app.models.model_registry import ModelRegistryEntry
    from app.models.prediction import Prediction
    from app.models.user import User
    from app.models.workflow_execution import WorkflowExecution


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Enterprise tenant boundary isolating users, data, models, and logs."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    settings: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    users: Mapped[list[User]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    documents: Mapped[list[Document]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list[Conversation]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    predictions: Mapped[list[Prediction]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    registered_models: Mapped[list[ModelRegistryEntry]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    workflow_executions: Mapped[list[WorkflowExecution]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="organization")
    invitations: Mapped[list[OrganizationInvitation]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
