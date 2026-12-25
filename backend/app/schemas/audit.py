"""Pydantic schemas for paginated audit log inspection."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    """Individual audit log record."""

    id: uuid.UUID
    organization_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    outcome: str
    ip_address: str | None = None
    user_agent: str | None = None
    details: dict[str, Any]
    created_at: datetime


class AuditLogPageResponse(BaseModel):
    """Paginated audit log query result."""

    items: list[AuditLogResponse]
    total: int
    limit: int
    offset: int
