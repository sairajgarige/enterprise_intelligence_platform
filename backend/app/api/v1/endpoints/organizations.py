"""Organization profile, creation, and invitation management endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_settings,
    get_client_meta,
    get_current_user,
    get_db_session,
    require_permissions,
)
from app.core.config import Settings
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.organization import (
    InvitationCreateRequest,
    InvitationResponse,
    InvitationVerifyResponse,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
)
from app.services.organization_service import (
    create_invitation,
    create_organization,
    get_organization,
    list_invitations,
    list_organizations,
    revoke_invitation,
    update_organization,
    verify_invitation_token,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.get(
    "/invitations/verify",
    response_model=InvitationVerifyResponse,
    summary="Verify a pending invitation token before registration",
)
def verify_invite(
    token: str = Query(..., min_length=16, max_length=512),
    db: Session = Depends(get_db_session),
) -> InvitationVerifyResponse:
    return verify_invitation_token(db, token)


@router.get(
    "",
    response_model=list[OrganizationResponse],
    summary="List accessible organizations",
)
def get_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> list[OrganizationResponse]:
    return list_organizations(db, current_user)


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new organization (Super Admin only)",
)
def post_organization(
    payload: OrganizationCreateRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.ORG_CREATE)),
    db: Session = Depends(get_db_session),
) -> OrganizationResponse:
    ip_address, user_agent = get_client_meta(request)
    return create_organization(
        db,
        current_user,
        payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Retrieve organization profile (tenant isolated)",
)
def get_organization_by_id(
    org_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.ORG_READ)),
    db: Session = Depends(get_db_session),
) -> OrganizationResponse:
    ip_address, user_agent = get_client_meta(request)
    return get_organization(db, current_user, org_id, ip_address=ip_address, user_agent=user_agent)


@router.patch(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Update organization profile (tenant isolated)",
)
def patch_organization(
    org_id: uuid.UUID,
    payload: OrganizationUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.ORG_UPDATE)),
    db: Session = Depends(get_db_session),
) -> OrganizationResponse:
    ip_address, user_agent = get_client_meta(request)
    return update_organization(
        db,
        current_user,
        org_id,
        payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/{org_id}/invitations",
    response_model=list[InvitationResponse],
    summary="List organization invitations (tenant isolated)",
)
def get_org_invitations(
    org_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_INVITE)),
    db: Session = Depends(get_db_session),
) -> list[InvitationResponse]:
    ip_address, user_agent = get_client_meta(request)
    return list_invitations(db, current_user, org_id, ip_address=ip_address, user_agent=user_agent)


@router.post(
    "/{org_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a new member to an organization",
)
def post_org_invitation(
    org_id: uuid.UUID,
    payload: InvitationCreateRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_INVITE)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> InvitationResponse:
    ip_address, user_agent = get_client_meta(request)
    return create_invitation(
        db,
        current_user,
        org_id,
        payload,
        settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.delete(
    "/{org_id}/invitations/{invitation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke a pending organization invitation",
)
def delete_org_invitation(
    org_id: uuid.UUID,
    invitation_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_INVITE)),
    db: Session = Depends(get_db_session),
) -> None:
    ip_address, user_agent = get_client_meta(request)
    revoke_invitation(
        db,
        current_user,
        org_id,
        invitation_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
