"""Authentication, refresh-token rotation, password reset, and profile services."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, UnauthorizedError
from app.core.logging import get_logger
from app.core.permissions import ROLE_LABELS, Role, get_permissions_for_role
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    password_needs_rehash,
    verify_password,
)
from app.models.auth_tokens import (
    OrganizationInvitation,
    PasswordResetToken,
    RefreshToken,
)
from app.models.organization import Organization
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    OrganizationSummary,
    PasswordResetConfirmRequest,
    PasswordResetRequestResponse,
    ProfileUpdateRequest,
    RegisterRequest,
    UserProfileResponse,
)
from app.services.audit_service import record_audit_event

logger = get_logger(__name__)

_SLUG_CLEAN_RE = re.compile(r"[^a-z0-9]+")


def as_utc(dt: datetime) -> datetime:
    """Normalize SQLite naive UTC datetimes to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def generate_unique_slug(db: Session, name: str, preferred_slug: str | None = None) -> str:
    """Derive a URL-safe unique organization slug."""
    base = preferred_slug or _SLUG_CLEAN_RE.sub("-", name.lower()).strip("-") or "org"
    base = base[:80]
    candidate = base
    suffix = 1
    while db.scalar(select(Organization.id).where(Organization.slug == candidate)) is not None:
        suffix += 1
        candidate = f"{base}-{suffix}"
    return candidate


def build_user_profile(user: User, org: Organization) -> UserProfileResponse:
    """Serialize a User + Organization into an API profile payload with permissions."""
    role_enum = Role(user.role)
    permissions = sorted(p.value for p in get_permissions_for_role(role_enum))
    return UserProfileResponse(
        id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        role_label=ROLE_LABELS.get(role_enum, user.role),
        is_active=user.is_active,
        is_verified=user.is_verified,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        permissions=permissions,
        organization=OrganizationSummary(
            id=org.id,
            name=org.name,
            slug=org.slug,
            is_active=org.is_active,
        ),
    )


def _issue_session_tokens(
    db: Session,
    *,
    user: User,
    org: Organization,
    settings: Settings,
    family_id: uuid.UUID | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[AuthTokenResponse, RefreshToken]:
    """Create a JWT access token and persist a hashed opaque refresh token."""
    access_token, expires_in = create_access_token(
        user_id=user.id,
        organization_id=user.organization_id,
        role=user.role,
        token_version=user.token_version,
        settings=settings,
    )
    raw_refresh = generate_opaque_token()
    refresh_record = RefreshToken(
        user_id=user.id,
        family_id=family_id or uuid.uuid4(),
        token_hash=hash_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
        ip_address=ip_address,
        user_agent=user_agent[:512] if user_agent else None,
    )
    db.add(refresh_record)
    db.flush()

    response = AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=expires_in,
        user=build_user_profile(user, org),
    )
    return response, refresh_record


def register_user(
    db: Session,
    payload: RegisterRequest,
    settings: Settings,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthTokenResponse:
    """Register a user via new organization creation or valid invitation acceptance."""
    normalized_email = payload.email.lower().strip()
    existing_user = db.scalar(select(User).where(User.email == normalized_email))
    if existing_user is not None:
        raise ConflictError("An account with this email address already exists.")

    now = datetime.now(timezone.utc)
    invitation: OrganizationInvitation | None = None

    if payload.invitation_token:
        token_digest = hash_token(payload.invitation_token)
        invitation = db.scalar(
            select(OrganizationInvitation).where(OrganizationInvitation.token_hash == token_digest)
        )
        if invitation is None or invitation.status != "pending":
            raise BadRequestError("Invitation token is invalid or no longer active.")
        if as_utc(invitation.expires_at) <= now:
            invitation.status = "expired"
            db.commit()
            raise BadRequestError("Invitation token has expired.")
        if invitation.email.lower() != normalized_email:
            raise BadRequestError("Invitation email does not match registration email.")

        org = db.get(Organization, invitation.organization_id)
        if org is None or not org.is_active:
            raise BadRequestError("Target organization is inactive or unavailable.")
        assigned_role = invitation.role
    else:
        if not payload.organization_name:
            raise BadRequestError(
                "Organization name is required when registering without an invitation."
            )
        slug = generate_unique_slug(db, payload.organization_name)
        org = Organization(name=payload.organization_name.strip(), slug=slug, is_active=True)
        db.add(org)
        db.flush()
        assigned_role = Role.ORG_ADMIN.value

    user = User(
        organization_id=org.id,
        email=normalized_email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=assigned_role,
        is_active=True,
        is_verified=invitation is not None,
        last_login_at=now,
    )
    db.add(user)
    db.flush()

    if invitation is not None:
        invitation.status = "accepted"
        invitation.accepted_at = now
        record_audit_event(
            db,
            action="user.invitation_accepted",
            resource_type="organization_invitations",
            resource_id=str(invitation.id),
            organization_id=org.id,
            actor_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"email": normalized_email, "role": assigned_role},
        )
    else:
        record_audit_event(
            db,
            action="org.created",
            resource_type="organizations",
            resource_id=str(org.id),
            organization_id=org.id,
            actor_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"slug": org.slug, "name": org.name},
        )

    record_audit_event(
        db,
        action="auth.register",
        resource_type="users",
        resource_id=str(user.id),
        organization_id=org.id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"email": normalized_email, "role": assigned_role},
    )

    auth_response, _ = _issue_session_tokens(
        db,
        user=user,
        org=org,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return auth_response


def authenticate_user(
    db: Session,
    payload: LoginRequest,
    settings: Settings,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthTokenResponse:
    """Authenticate email/password credentials and issue a new session token pair."""
    normalized_email = payload.email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email))

    if user is None or not verify_password(payload.password, user.hashed_password):
        record_audit_event(
            db,
            action="auth.login_failed",
            resource_type="users",
            resource_id=str(user.id) if user else None,
            organization_id=user.organization_id if user else None,
            actor_id=user.id if user else None,
            outcome="failure",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"email": normalized_email},
            commit=True,
        )
        raise UnauthorizedError("Invalid email or password.")

    if not user.is_active:
        record_audit_event(
            db,
            action="auth.login_failed",
            resource_type="users",
            resource_id=str(user.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            outcome="denied",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "user_inactive"},
            commit=True,
        )
        raise UnauthorizedError("This account has been deactivated.")

    org = db.get(Organization, user.organization_id)
    if org is None or not org.is_active:
        raise UnauthorizedError("Your organization is currently inactive.")

    # Transparently upgrade Argon2 parameters if policy strengthens.
    if password_needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(payload.password)

    user.last_login_at = datetime.now(timezone.utc)

    auth_response, _ = _issue_session_tokens(
        db,
        user=user,
        org=org,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    record_audit_event(
        db,
        action="auth.login",
        resource_type="users",
        resource_id=str(user.id),
        organization_id=org.id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return auth_response


def rotate_refresh_token(
    db: Session,
    raw_refresh_token: str,
    settings: Settings,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuthTokenResponse:
    """Validate and rotate a refresh token, detecting replay of revoked tokens."""
    if not raw_refresh_token:
        raise UnauthorizedError("Refresh token is required.")

    now = datetime.now(timezone.utc)
    token_digest = hash_token(raw_refresh_token)
    existing = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))

    if existing is None:
        raise UnauthorizedError("Invalid refresh token.")

    user = db.get(User, existing.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is inactive or unavailable.")

    # Reuse detection: if an already-revoked token is replayed, revoke the entire family.
    if existing.revoked_at is not None:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == existing.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        record_audit_event(
            db,
            action="auth.refresh_token_reuse_detected",
            resource_type="refresh_tokens",
            resource_id=str(existing.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            outcome="denied",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"family_id": str(existing.family_id)},
            commit=True,
        )
        raise UnauthorizedError("Refresh token reuse detected. Please sign in again.")

    if as_utc(existing.expires_at) <= now:
        existing.revoked_at = now
        db.commit()
        raise UnauthorizedError("Refresh token has expired. Please sign in again.")

    org = db.get(Organization, user.organization_id)
    if org is None or not org.is_active:
        raise UnauthorizedError("Organization is inactive.")

    auth_response, new_record = _issue_session_tokens(
        db,
        user=user,
        org=org,
        settings=settings,
        family_id=existing.family_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    existing.revoked_at = now
    existing.replaced_by_id = new_record.id

    record_audit_event(
        db,
        action="auth.token_refresh",
        resource_type="refresh_tokens",
        resource_id=str(new_record.id),
        organization_id=org.id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    return auth_response


def logout_user(
    db: Session,
    *,
    raw_refresh_token: str | None = None,
    current_user: User | None = None,
    revoke_all: bool = False,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Revoke current refresh token or all active sessions for the authenticated user."""
    now = datetime.now(timezone.utc)
    actor_id = current_user.id if current_user else None
    org_id = current_user.organization_id if current_user else None

    if revoke_all and current_user is not None:
        current_user.token_version += 1
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == current_user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
    elif raw_refresh_token:
        token_digest = hash_token(raw_refresh_token)
        token_row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
        if token_row is not None and token_row.revoked_at is None:
            token_row.revoked_at = now
            if actor_id is None:
                actor_id = token_row.user_id
                user_row = db.get(User, token_row.user_id)
                org_id = user_row.organization_id if user_row else None

    record_audit_event(
        db,
        action="auth.logout",
        resource_type="users",
        resource_id=str(actor_id) if actor_id else None,
        organization_id=org_id,
        actor_id=actor_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"revoke_all": revoke_all},
        commit=True,
    )


def request_password_reset(
    db: Session,
    email: str,
    settings: Settings,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> PasswordResetRequestResponse:
    """Issue a single-use password reset token without revealing whether the email exists."""
    normalized_email = email.lower().strip()
    user = db.scalar(select(User).where(User.email == normalized_email, User.is_active.is_(True)))

    dev_token: str | None = None
    if user is not None:
        now = datetime.now(timezone.utc)
        # Invalidate any previously unused reset tokens for this user.
        db.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
            .values(used_at=now)
        )
        raw_token = generate_opaque_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
            )
        )
        record_audit_event(
            db,
            action="auth.password_reset_requested",
            resource_type="users",
            resource_id=str(user.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()

        if settings.expose_dev_tokens and settings.environment in ("development", "test"):
            dev_token = raw_token
        else:
            logger.info("Password reset token generated for user_id=%s (email delivery required)", user.id)

    return PasswordResetRequestResponse(
        message="If an account matches that email, password reset instructions have been issued.",
        dev_reset_token=dev_token,
    )


def confirm_password_reset(
    db: Session,
    payload: PasswordResetConfirmRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Validate reset token, update password hash, and invalidate all active sessions."""
    now = datetime.now(timezone.utc)
    token_digest = hash_token(payload.token)
    reset_row = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_digest)
    )
    if reset_row is None or reset_row.used_at is not None or as_utc(reset_row.expires_at) <= now:
        raise BadRequestError("Password reset token is invalid or expired.")

    user = db.get(User, reset_row.user_id)
    if user is None or not user.is_active:
        raise BadRequestError("Account is inactive or unavailable.")

    user.hashed_password = hash_password(payload.new_password)
    user.token_version += 1
    reset_row.used_at = now

    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    record_audit_event(
        db,
        action="auth.password_reset_completed",
        resource_type="users",
        resource_id=str(user.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        commit=True,
    )


def update_own_profile(
    db: Session,
    user: User,
    payload: ProfileUpdateRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UserProfileResponse:
    """Allow an authenticated user to update their name and/or password."""
    changed_fields: list[str] = []

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changed_fields.append("full_name")

    if payload.new_password is not None:
        if not payload.current_password:
            raise BadRequestError("Current password is required to set a new password.")
        if not verify_password(payload.current_password, user.hashed_password):
            raise UnauthorizedError("Current password is incorrect.")
        user.hashed_password = hash_password(payload.new_password)
        user.token_version += 1
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        changed_fields.append("password")

    if changed_fields:
        record_audit_event(
            db,
            action="auth.profile_updated",
            resource_type="users",
            resource_id=str(user.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"fields": changed_fields},
            commit=True,
        )

    org = db.get(Organization, user.organization_id)
    assert org is not None
    return build_user_profile(user, org)
