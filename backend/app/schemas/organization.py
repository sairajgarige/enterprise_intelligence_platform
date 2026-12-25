"""Pydantic schemas for organization management, user administration, and invitations."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field

from app.core.permissions import Role


class OrganizationCreateRequest(BaseModel):
    """Create a new enterprise organization (Super Admin only)."""

    name: str = Field(min_length=2, max_length=200)
    slug: str | None = Field(default=None, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    description: str | None = Field(default=None, max_length=2000)
    settings: dict[str, Any] = Field(default_factory=dict)


class OrganizationUpdateRequest(BaseModel):
    """Update organization profile details."""

    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    settings: dict[str, Any] | None = None


class OrganizationResponse(BaseModel):
    """Full organization profile returned by management endpoints."""

    id: uuid.UUID
    name: str
    slug: str
    description: str | None = None
    is_active: bool
    settings: dict[str, Any]
    member_count: int = 0
    created_at: datetime
    updated_at: datetime


class ManagedUserResponse(BaseModel):
    """Organization-scoped user record for admin directory views."""

    id: uuid.UUID
    organization_id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    role_label: str
    is_active: bool
    is_verified: bool
    last_login_at: datetime | None = None
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Admin update payload for user profile or active state."""

    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    is_active: bool | None = None


class UserRoleAssignRequest(BaseModel):
    """Role assignment payload validated strictly against RBAC rules."""

    role: Role


class InvitationCreateRequest(BaseModel):
    """Invite a new member to an organization with a pre-assigned role."""

    email: EmailStr
    role: Role = Field(default=Role.EMPLOYEE)


class InvitationResponse(BaseModel):
    """Invitation metadata returned to administrators."""

    id: uuid.UUID
    organization_id: uuid.UUID
    email: EmailStr
    role: str
    role_label: str
    status: str
    expires_at: datetime
    accepted_at: datetime | None = None
    created_at: datetime
    dev_invitation_token: str | None = None


class InvitationVerifyResponse(BaseModel):
    """Public metadata allowing the registration screen to prefill an invite."""

    valid: bool
    organization_name: str
    email: EmailStr
    role: str
    role_label: str
    expires_at: datetime
