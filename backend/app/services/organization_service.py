"""Organization management, user directory, role assignment, and invitation services."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.permissions import ROLE_LABELS, Role
from app.core.security import generate_opaque_token, hash_token
from app.models.auth_tokens import OrganizationInvitation
from app.models.organization import Organization
from app.models.user import User
from app.schemas.organization import (
    InvitationCreateRequest,
    InvitationResponse,
    InvitationVerifyResponse,
    ManagedUserResponse,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
    UserUpdateRequest,
)
from app.services.audit_service import record_audit_event
from app.services.auth_service import as_utc, generate_unique_slug


def _serialize_org(db: Session, org: Organization) -> OrganizationResponse:
    member_count = (
        db.scalar(select(func.count(User.id)).where(User.organization_id == org.id)) or 0
    )
    return OrganizationResponse(
        id=org.id,
        name=org.name,
        slug=org.slug,
        description=org.description,
        is_active=org.is_active,
        settings=org.settings or {},
        member_count=int(member_count),
        created_at=org.created_at,
        updated_at=org.updated_at,
    )


def serialize_managed_user(user: User) -> ManagedUserResponse:
    """Serialize a user entity for organization administration views."""
    role_enum = Role(user.role)
    return ManagedUserResponse(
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
    )


def _serialize_invitation(
    invitation: OrganizationInvitation,
    dev_token: str | None = None,
) -> InvitationResponse:
    role_enum = Role(invitation.role)
    return InvitationResponse(
        id=invitation.id,
        organization_id=invitation.organization_id,
        email=invitation.email,
        role=invitation.role,
        role_label=ROLE_LABELS.get(role_enum, invitation.role),
        status=invitation.status,
        expires_at=invitation.expires_at,
        accepted_at=invitation.accepted_at,
        created_at=invitation.created_at,
        dev_invitation_token=dev_token,
    )


def enforce_org_isolation(
    db: Session,
    *,
    actor: User,
    target_org_id: uuid.UUID,
    resource_type: str,
    resource_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Deny cross-organization access unless caller is a Super Administrator."""
    if actor.role == Role.SUPER_ADMIN.value:
        return
    if actor.organization_id != target_org_id:
        record_audit_event(
            db,
            action="access.denied",
            resource_type=resource_type,
            resource_id=resource_id or str(target_org_id),
            organization_id=actor.organization_id,
            actor_id=actor.id,
            outcome="denied",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"attempted_organization_id": str(target_org_id)},
            commit=True,
        )
        raise ForbiddenError("Cross-organization access is forbidden.")


def list_organizations(db: Session, actor: User) -> list[OrganizationResponse]:
    """Return all organizations for Super Admin, or only the caller's organization."""
    if actor.role == Role.SUPER_ADMIN.value:
        orgs = db.scalars(select(Organization).order_by(Organization.created_at.desc())).all()
    else:
        org = db.get(Organization, actor.organization_id)
        orgs = [org] if org else []
    return [_serialize_org(db, org) for org in orgs]


def create_organization(
    db: Session,
    actor: User,
    payload: OrganizationCreateRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrganizationResponse:
    """Create a new enterprise organization (caller verified as Super Admin)."""
    if payload.slug:
        existing = db.scalar(select(Organization.id).where(Organization.slug == payload.slug))
        if existing is not None:
            raise ConflictError(f"Organization slug '{payload.slug}' is already in use.")
        slug = payload.slug
    else:
        slug = generate_unique_slug(db, payload.name)

    org = Organization(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        settings=payload.settings,
        is_active=True,
    )
    db.add(org)
    db.flush()

    record_audit_event(
        db,
        action="org.created",
        resource_type="organizations",
        resource_id=str(org.id),
        organization_id=org.id,
        actor_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"name": org.name, "slug": org.slug},
        commit=True,
    )
    return _serialize_org(db, org)


def get_organization(
    db: Session,
    actor: User,
    org_id: uuid.UUID,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrganizationResponse:
    """Fetch a single organization enforcing tenant isolation."""
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=org_id,
        resource_type="organizations",
        resource_id=str(org_id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    org = db.get(Organization, org_id)
    if org is None:
        raise NotFoundError("Organization not found.")
    return _serialize_org(db, org)


def update_organization(
    db: Session,
    actor: User,
    org_id: uuid.UUID,
    payload: OrganizationUpdateRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrganizationResponse:
    """Update organization profile enforcing tenant isolation."""
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=org_id,
        resource_type="organizations",
        resource_id=str(org_id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    org = db.get(Organization, org_id)
    if org is None:
        raise NotFoundError("Organization not found.")

    changed: list[str] = []
    if payload.name is not None:
        org.name = payload.name.strip()
        changed.append("name")
    if payload.description is not None:
        org.description = payload.description
        changed.append("description")
    if payload.settings is not None:
        org.settings = payload.settings
        changed.append("settings")

    if changed:
        record_audit_event(
            db,
            action="org.updated",
            resource_type="organizations",
            resource_id=str(org.id),
            organization_id=org.id,
            actor_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"fields": changed},
            commit=True,
        )
    return _serialize_org(db, org)


def list_org_users(
    db: Session,
    actor: User,
    requested_org_id: uuid.UUID | None = None,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> list[ManagedUserResponse]:
    """List users strictly scoped to an organization."""
    target_org_id = requested_org_id or actor.organization_id
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=target_org_id,
        resource_type="users",
        resource_id=str(target_org_id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    users = db.scalars(
        select(User)
        .where(User.organization_id == target_org_id)
        .order_by(User.created_at.desc())
    ).all()
    return [serialize_managed_user(user) for user in users]


def get_managed_user(
    db: Session,
    actor: User,
    user_id: uuid.UUID,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ManagedUserResponse:
    """Fetch a single user while enforcing organization isolation."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=user.organization_id,
        resource_type="users",
        resource_id=str(user.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return serialize_managed_user(user)


def update_managed_user(
    db: Session,
    actor: User,
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ManagedUserResponse:
    """Update user profile or active status within the caller's organization."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=user.organization_id,
        resource_type="users",
        resource_id=str(user.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )

    if user.role == Role.SUPER_ADMIN.value and actor.role != Role.SUPER_ADMIN.value:
        raise ForbiddenError("Only a Super Administrator can modify a Super Administrator.")

    changed: list[str] = []
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changed.append("full_name")

    if payload.is_active is not None:
        if user.id == actor.id and not payload.is_active:
            raise BadRequestError("You cannot deactivate your own account.")
        if user.is_active != payload.is_active:
            user.is_active = payload.is_active
            if not payload.is_active:
                user.token_version += 1
            changed.append("is_active")

    if changed:
        record_audit_event(
            db,
            action="user.status_updated" if "is_active" in changed else "user.updated",
            resource_type="users",
            resource_id=str(user.id),
            organization_id=user.organization_id,
            actor_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"fields": changed, "is_active": user.is_active},
            commit=True,
        )
    return serialize_managed_user(user)


def assign_user_role(
    db: Session,
    actor: User,
    user_id: uuid.UUID,
    new_role: Role,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> ManagedUserResponse:
    """Assign an RBAC role while preventing privilege escalation and orphan orgs."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=user.organization_id,
        resource_type="users",
        resource_id=str(user.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )

    if new_role == Role.SUPER_ADMIN and actor.role != Role.SUPER_ADMIN.value:
        raise ForbiddenError("Only a Super Administrator can assign the Super Administrator role.")
    if user.role == Role.SUPER_ADMIN.value and actor.role != Role.SUPER_ADMIN.value:
        raise ForbiddenError("Only a Super Administrator can modify a Super Administrator.")

    if user.role == Role.ORG_ADMIN.value and new_role != Role.ORG_ADMIN:
        admin_count = db.scalar(
            select(func.count(User.id)).where(
                User.organization_id == user.organization_id,
                User.role == Role.ORG_ADMIN.value,
                User.is_active.is_(True),
            )
        )
        if (admin_count or 0) <= 1:
            raise BadRequestError(
                "Cannot remove the last active Organization Administrator from the organization."
            )

    previous_role = user.role
    user.role = new_role.value
    user.token_version += 1

    record_audit_event(
        db,
        action="user.role_updated",
        resource_type="users",
        resource_id=str(user.id),
        organization_id=user.organization_id,
        actor_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"previous_role": previous_role, "new_role": new_role.value},
        commit=True,
    )
    return serialize_managed_user(user)


def create_invitation(
    db: Session,
    actor: User,
    org_id: uuid.UUID,
    payload: InvitationCreateRequest,
    settings: Settings,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> InvitationResponse:
    """Create a hashed organization invitation for a prospective member."""
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=org_id,
        resource_type="organization_invitations",
        resource_id=str(org_id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    if payload.role == Role.SUPER_ADMIN:
        raise BadRequestError("Super Administrator accounts cannot be created via invitation.")

    org = db.get(Organization, org_id)
    if org is None or not org.is_active:
        raise NotFoundError("Organization not found or inactive.")

    normalized_email = payload.email.lower().strip()
    if db.scalar(select(User.id).where(User.email == normalized_email)) is not None:
        raise ConflictError("A user with this email already exists.")

    existing_pending = db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == org_id,
            OrganizationInvitation.email == normalized_email,
            OrganizationInvitation.status == "pending",
        )
    )
    if existing_pending is not None:
        existing_pending.status = "revoked"

    raw_token = generate_opaque_token()
    invitation = OrganizationInvitation(
        organization_id=org_id,
        invited_by_id=actor.id,
        email=normalized_email,
        role=payload.role.value,
        token_hash=hash_token(raw_token),
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.invitation_expire_hours),
    )
    db.add(invitation)
    db.flush()

    record_audit_event(
        db,
        action="user.invited",
        resource_type="organization_invitations",
        resource_id=str(invitation.id),
        organization_id=org_id,
        actor_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"email": normalized_email, "role": payload.role.value},
        commit=True,
    )

    dev_token = (
        raw_token
        if settings.expose_dev_tokens and settings.environment in ("development", "test")
        else None
    )
    return _serialize_invitation(invitation, dev_token=dev_token)


def list_invitations(
    db: Session,
    actor: User,
    org_id: uuid.UUID,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> list[InvitationResponse]:
    """List invitations scoped strictly to an organization."""
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=org_id,
        resource_type="organization_invitations",
        resource_id=str(org_id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    rows = db.scalars(
        select(OrganizationInvitation)
        .where(OrganizationInvitation.organization_id == org_id)
        .order_by(OrganizationInvitation.created_at.desc())
    ).all()
    return [_serialize_invitation(row) for row in rows]


def revoke_invitation(
    db: Session,
    actor: User,
    org_id: uuid.UUID,
    invitation_id: uuid.UUID,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Revoke a pending organization invitation."""
    enforce_org_isolation(
        db,
        actor=actor,
        target_org_id=org_id,
        resource_type="organization_invitations",
        resource_id=str(invitation_id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    invitation = db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == org_id,
        )
    )
    if invitation is None:
        raise NotFoundError("Invitation not found.")
    if invitation.status != "pending":
        raise BadRequestError("Only pending invitations can be revoked.")

    invitation.status = "revoked"
    record_audit_event(
        db,
        action="user.invitation_revoked",
        resource_type="organization_invitations",
        resource_id=str(invitation.id),
        organization_id=org_id,
        actor_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        commit=True,
    )


def verify_invitation_token(db: Session, raw_token: str) -> InvitationVerifyResponse:
    """Verify a pending invitation token for pre-filling the registration UI."""
    now = datetime.now(timezone.utc)
    invitation = db.scalar(
        select(OrganizationInvitation).where(OrganizationInvitation.token_hash == hash_token(raw_token))
    )
    if invitation is None or invitation.status != "pending" or as_utc(invitation.expires_at) <= now:
        raise BadRequestError("Invitation link is invalid or expired.")

    org = db.get(Organization, invitation.organization_id)
    if org is None or not org.is_active:
        raise BadRequestError("Target organization is inactive.")

    role_enum = Role(invitation.role)
    return InvitationVerifyResponse(
        valid=True,
        organization_name=org.name,
        email=invitation.email,
        role=invitation.role,
        role_label=ROLE_LABELS.get(role_enum, invitation.role),
        expires_at=invitation.expires_at,
    )
