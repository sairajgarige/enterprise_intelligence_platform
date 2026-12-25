"""Health verification services for database and cache dependencies."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from sqlalchemy import text

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.session import get_engine
from app.schemas.health import DependencyStatus, HealthCheckResponse

logger = get_logger(__name__)


def probe_database(settings: Settings) -> DependencyStatus:
    """Measure connectivity and latency against the configured SQL database."""
    start = time.perf_counter()
    try:
        engine = get_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return DependencyStatus(
            status="up",
            latency_ms=latency_ms,
            backend=settings.database_backend,
        )
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        logger.warning("Database probe failed: %s", exc.__class__.__name__)
        return DependencyStatus(
            status="down",
            latency_ms=latency_ms,
            backend=settings.database_backend,
            detail=f"Connection failed ({exc.__class__.__name__})",
        )


def probe_redis(settings: Settings) -> DependencyStatus:
    """Check Redis availability if a URL is configured and client package is installed."""
    if not settings.redis_url:
        return DependencyStatus(status="not_configured", backend="redis")

    try:
        import redis  # type: ignore[import-untyped]
    except ImportError:
        return DependencyStatus(
            status="not_configured",
            backend="redis",
            detail="redis client package not installed",
        )

    start = time.perf_counter()
    client = None
    try:
        client = redis.from_url(
            settings.redis_url,
            socket_connect_timeout=settings.redis_connect_timeout_seconds,
            socket_timeout=settings.redis_connect_timeout_seconds,
        )
        client.ping()
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return DependencyStatus(status="up", latency_ms=latency_ms, backend="redis")
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        logger.debug("Redis probe failed: %s", exc.__class__.__name__)
        return DependencyStatus(
            status="down",
            latency_ms=latency_ms,
            backend="redis",
            detail=f"Unreachable ({exc.__class__.__name__})",
        )
    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass


def build_health_report(settings: Settings) -> HealthCheckResponse:
    """Assemble full health report across API dependencies."""
    db_status = probe_database(settings)
    redis_status = probe_redis(settings)

    if db_status.status != "up":
        overall = "unhealthy"
    elif redis_status.status == "down":
        overall = "degraded"
    else:
        overall = "healthy"

    return HealthCheckResponse(
        status=overall,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
        dependencies={
            "database": db_status,
            "redis": redis_status,
        },
    )
