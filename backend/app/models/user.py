"""User ORM model with role-based access attributes."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.auth_tokens import (
        OrganizationInvitation,
        PasswordResetToken,
        RefreshToken,
    )
    from app.models.conversation import Conversation
    from app.models.document import Document
    from app.models.model_registry import ModelRegistryEntry
    from app.models.organization import Organization
    from app.models.prediction import Prediction
    from app.models.workflow_execution import WorkflowExecution


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Authenticated platform user scoped to an enterprise organization."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('super_admin', 'org_admin', 'business_manager', 'hr_manager', "
            "'data_analyst', 'support_manager', 'it_ops_manager', 'employee')",
            name="valid_user_role",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="employee", nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[Organization] = relationship(back_populates="users")
    uploaded_documents: Mapped[list[Document]] = relationship(back_populates="uploaded_by")
    conversations: Mapped[list[Conversation]] = relationship(back_populates="user")
    predictions: Mapped[list[Prediction]] = relationship(back_populates="requested_by")
    registered_models: Mapped[list[ModelRegistryEntry]] = relationship(back_populates="created_by")
    workflow_executions: Mapped[list[WorkflowExecution]] = relationship(back_populates="triggered_by")
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="actor")
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    password_reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    sent_invitations: Mapped[list[OrganizationInvitation]] = relationship(
        back_populates="invited_by",
    )
