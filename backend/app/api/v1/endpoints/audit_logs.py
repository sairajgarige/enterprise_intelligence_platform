"""Tenant-scoped audit log inspection endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_client_meta, get_db_session, require_permissions
from app.core.permissions import Permission, Role
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit import AuditLogPageResponse, AuditLogResponse
from app.services.organization_service import enforce_org_isolation

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get(
    "",
    response_model=AuditLogPageResponse,
    summary="Query organization-scoped audit logs",
)
def list_audit_logs(
    request: Request,
    organization_id: uuid.UUID | None = Query(default=None),
    action: str | None = Query(default=None, max_length=120),
    outcome: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_permissions(Permission.AUDIT_READ)),
    db: Session = Depends(get_db_session),
) -> AuditLogPageResponse:
    filters = []
    if current_user.role == Role.SUPER_ADMIN.value:
        if organization_id is not None:
            filters.append(AuditLog.organization_id == organization_id)
    else:
        target_org = organization_id or current_user.organization_id
        ip_address, user_agent = get_client_meta(request)
        enforce_org_isolation(
            db,
            actor=current_user,
            target_org_id=target_org,
            resource_type="audit_logs",
            resource_id=str(target_org),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        filters.append(AuditLog.organization_id == current_user.organization_id)

    if action:
        filters.append(AuditLog.action.contains(action.strip()))
    if outcome:
        filters.append(AuditLog.outcome == outcome.strip())

    total = db.scalar(select(func.count(AuditLog.id)).where(*filters)) or 0
    rows = db.scalars(
        select(AuditLog)
        .where(*filters)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return AuditLogPageResponse(
        items=[AuditLogResponse.model_validate(row, from_attributes=True) for row in rows],
        total=int(total),
        limit=limit,
        offset=offset,
    )
