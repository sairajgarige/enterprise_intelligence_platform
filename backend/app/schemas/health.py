"""Health-check response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class DependencyStatus(BaseModel):
    """Health status for an external infrastructure dependency."""

    status: Literal["up", "down", "not_configured"]
    latency_ms: float | None = None
    backend: str | None = None
    detail: str | None = None


class HealthCheckResponse(BaseModel):
    """Aggregated service health report."""

    status: Literal["healthy", "degraded", "unhealthy"]
    service: str
    version: str
    environment: str
    timestamp: datetime
    dependencies: dict[str, DependencyStatus]
