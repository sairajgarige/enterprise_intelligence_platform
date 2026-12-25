"""Pydantic schemas for authentication, tokens, and current-user profile."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import validate_password_strength


class OrganizationSummary(BaseModel):
    """Compact organization metadata attached to user responses."""

    id: uuid.UUID
    name: str
    slug: str
    is_active: bool


class UserProfileResponse(BaseModel):
    """Authenticated user profile including resolved RBAC permissions."""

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
    permissions: list[str]
    organization: OrganizationSummary


class RegisterRequest(BaseModel):
    """Register a new user either creating a new organization or accepting an invite."""

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    organization_name: str | None = Field(default=None, min_length=2, max_length=200)
    invitation_token: str | None = Field(default=None, min_length=16, max_length=512)

    @field_validator("password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned


class LoginRequest(BaseModel):
    """Email/password authentication payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Optional JSON refresh token payload (HttpOnly cookie is preferred for browsers)."""

    refresh_token: str | None = Field(default=None, max_length=512)


class LogoutRequest(BaseModel):
    """Logout payload supporting single-session or all-session revocation."""

    refresh_token: str | None = Field(default=None, max_length=512)
    revoke_all: bool = False


class AuthTokenResponse(BaseModel):
    """Authentication response issuing access and rotated refresh tokens."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfileResponse


class ProfileUpdateRequest(BaseModel):
    """Self-service profile update payload."""

    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    current_password: str | None = Field(default=None, min_length=1, max_length=128)
    new_password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password_policy(cls, value: str | None) -> str | None:
        if value is not None:
            return validate_password_strength(value)
        return value


class PasswordResetRequest(BaseModel):
    """Request a password reset email/token."""

    email: EmailStr


class PasswordResetRequestResponse(BaseModel):
    """Non-enumerating response to password reset request."""

    message: str
    dev_reset_token: str | None = None


class PasswordResetConfirmRequest(BaseModel):
    """Complete a password reset using a valid single-use reset token."""

    token: str = Field(min_length=16, max_length=512)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_reset_password_policy(cls, value: str) -> str:
        return validate_password_strength(value)
