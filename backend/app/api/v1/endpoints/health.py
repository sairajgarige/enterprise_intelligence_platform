"""Liveness, readiness, and dependency health-check endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_app_settings
from app.core.config import Settings
from app.schemas.health import HealthCheckResponse
from app.services.health_service import build_health_report

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=HealthCheckResponse,
    summary="Comprehensive service health check",
)
def health_check(
    response: Response,
    settings: Settings = Depends(get_app_settings),
) -> HealthCheckResponse:
    """Return aggregated health status for database and cache dependencies."""
    report = build_health_report(settings)
    if report.status == "unhealthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return report


@router.get(
    "/live",
    summary="Kubernetes/Docker liveness probe",
)
def liveness_probe(settings: Settings = Depends(get_app_settings)) -> dict[str, str]:
    """Confirm that the API process is alive and responsive."""
    return {
        "status": "alive",
        "version": settings.app_version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get(
    "/ready",
    response_model=HealthCheckResponse,
    summary="Strict readiness probe",
)
def readiness_probe(
    response: Response,
    settings: Settings = Depends(get_app_settings),
) -> HealthCheckResponse:
    """Confirm the service and required database dependency are ready for traffic."""
    report = build_health_report(settings)
    if report.dependencies["database"].status != "up":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return report
