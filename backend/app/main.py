"""FastAPI application factory and main entry point."""

from __future__ import annotations

import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

# Ensure sibling engine packages (ai_engine, ml_engine, nlp_engine, data_engineering)
# remain importable when uvicorn is launched directly from `backend/`.
_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Register ORM models with SQLAlchemy metadata on startup.
from app import models as _models  # noqa: F401
from app.api.v1.endpoints import monitoring as monitoring_endpoints
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import AuthContextMiddleware, RequestContextMiddleware
from app.db.session import dispose_db_engine, init_db_engine

logger = get_logger(__name__)


def create_application(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def app_lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        """Manage application startup and shutdown resources using resolved settings."""
        configure_logging(log_level=cfg.log_level, log_json=cfg.log_json)
        init_db_engine(cfg)
        logger.info(
            "Starting %s v%s [env=%s, db=%s]",
            cfg.app_name,
            cfg.app_version,
            cfg.environment,
            cfg.database_backend,
        )
        try:
            yield
        finally:
            dispose_db_engine()
            logger.info("Shutdown complete for %s", cfg.app_name)

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "Enterprise Intelligence & Autonomous AI Platform API. "
            "Phase 1 provides the modular core foundation, health checks, "
            "and database schema architecture."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{cfg.api_v1_prefix}/openapi.json",
        lifespan=app_lifespan,
    )

    app.state.settings = cfg

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(AuthContextMiddleware, settings=cfg)
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)
    app.include_router(monitoring_endpoints.router)
    app.include_router(api_v1_router, prefix=cfg.api_v1_prefix)

    @app.get("/", tags=["Root"], summary="API root metadata")
    def root() -> dict[str, str]:
        return {
            "service": cfg.app_name,
            "version": cfg.app_version,
            "docs": "/docs",
            "health": f"{cfg.api_v1_prefix}/health",
            "health_root": "/health",
            "system_info": f"{cfg.api_v1_prefix}/system/info",
        }

    @app.get("/health", tags=["Health"], summary="Root health check for Render/Docker/load balancers")
    def root_health() -> JSONResponse:
        from app.services.health_service import probe_database

        db_health = probe_database(cfg)
        is_up = db_health.status == "up"
        return JSONResponse(
            status_code=status.HTTP_200_OK if is_up else status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "ok" if is_up else "unhealthy",
                "service": cfg.app_name,
                "version": cfg.app_version,
                "environment": cfg.environment,
                "database": db_health.status,
                "storage_backend": cfg.storage_backend,
            },
        )

    return app


app = create_application()
