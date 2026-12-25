"""Shared Pydantic response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Structured error body returned by centralized exception handlers."""

    code: str
    message: str
    details: Any | None = None
    request_id: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Top-level error response envelope."""

    error: ErrorDetail


class PlatformInfoResponse(BaseModel):
    """Platform foundation metadata returned by `/api/v1/system/info`."""

    name: str
    version: str
    environment: str
    api_version: str
    database_backend: str
    registered_tables: list[str] = Field(default_factory=list)
    implemented_phase: int = 1
    modules_status: dict[str, str] = Field(default_factory=dict)
