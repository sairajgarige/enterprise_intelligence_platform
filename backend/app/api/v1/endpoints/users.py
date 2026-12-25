"""Organization-scoped user management and RBAC role assignment endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_meta, get_db_session, require_permissions
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.organization import (
    ManagedUserResponse,
    UserRoleAssignRequest,
    UserUpdateRequest,
)
from app.services.organization_service import (
    assign_user_role,
    get_managed_user,
    list_org_users,
    update_managed_user,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=list[ManagedUserResponse],
    summary="List users within the caller's organization",
)
def get_users(
    request: Request,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_permissions(Permission.USERS_READ)),
    db: Session = Depends(get_db_session),
) -> list[ManagedUserResponse]:
    ip_address, user_agent = get_client_meta(request)
    return list_org_users(
        db,
        current_user,
        requested_org_id=organization_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/{user_id}",
    response_model=ManagedUserResponse,
    summary="Retrieve a user profile (tenant isolated)",
)
def get_user_by_id(
    user_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_READ)),
    db: Session = Depends(get_db_session),
) -> ManagedUserResponse:
    ip_address, user_agent = get_client_meta(request)
    return get_managed_user(db, current_user, user_id, ip_address=ip_address, user_agent=user_agent)


@router.patch(
    "/{user_id}",
    response_model=ManagedUserResponse,
    summary="Update user profile or active status (tenant isolated)",
)
def patch_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_UPDATE)),
    db: Session = Depends(get_db_session),
) -> ManagedUserResponse:
    ip_address, user_agent = get_client_meta(request)
    return update_managed_user(
        db,
        current_user,
        user_id,
        payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.patch(
    "/{user_id}/role",
    response_model=ManagedUserResponse,
    summary="Assign an enterprise RBAC role (tenant isolated)",
)
def patch_user_role(
    user_id: uuid.UUID,
    payload: UserRoleAssignRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.USERS_ASSIGN_ROLE)),
    db: Session = Depends(get_db_session),
) -> ManagedUserResponse:
    ip_address, user_agent = get_client_meta(request)
    return assign_user_role(
        db,
        current_user,
        user_id,
        payload.role,
        ip_address=ip_address,
        user_agent=user_agent,
    )
