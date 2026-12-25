"""System metadata endpoints for architecture and platform discovery."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_app_settings
from app.core.config import Settings
from app.db.base import Base
from app.schemas.common import PlatformInfoResponse

router = APIRouter(prefix="/system", tags=["System"])


@router.get(
    "/info",
    response_model=PlatformInfoResponse,
    summary="Platform foundation metadata",
)
def get_system_info(settings: Settings = Depends(get_app_settings)) -> PlatformInfoResponse:
    """Return non-sensitive runtime configuration and registered database schema metadata."""
    return PlatformInfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        api_version="v1",
        database_backend=settings.database_backend,
        registered_tables=sorted(Base.metadata.tables.keys()),
        implemented_phase=10,
        modules_status={
            "backend_core": "ready",
            "database_schema": "ready",
            "frontend_shell": "ready",
            "infrastructure": "configured",
            "authentication": "ready",
            "organization_management": "ready",
            "audit_logging": "ready",
            "nlp_engine": "ready",
            "customer_intelligence": "ready",
            "rag_engine": "ready",
            "data_engineering": "ready",
            "ml_engine": "ready",
            "anomaly_detection": "ready",
            "ai_engine": "ready",
            "agent_workflows": "ready",
            "decision_intelligence": "ready",
            "mlops_monitoring": "ready",
            "ci_cd": "configured",
        },
    )
