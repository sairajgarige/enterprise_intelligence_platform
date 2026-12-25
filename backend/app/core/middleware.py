"""HTTP middleware for request ID correlation and access timing logs."""

from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import Settings
from app.core.logging import get_logger, request_id_ctx
from app.core.metrics import HTTP_REQUEST_DURATION, HTTP_REQUESTS_TOTAL
from app.core.security import decode_access_token

logger = get_logger("app.access")


class AuthContextMiddleware(BaseHTTPMiddleware):
    """Best-effort middleware extracting authenticated JWT claims onto `request.state`.

    Public endpoints remain accessible; protected endpoints enforce authorization strictly
    via FastAPI dependencies (`get_current_user`, `require_permissions`, tenant checks).
    """

    def __init__(self, app, settings: Settings) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._settings = settings

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.user_id = None
        request.state.organization_id = None
        request.state.user_role = None

        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            raw_token = auth_header[7:].strip()
            if raw_token:
                try:
                    payload = decode_access_token(raw_token, self._settings)
                    request.state.user_id = payload.get("sub")
                    request.state.organization_id = payload.get("org_id")
                    request.state.user_role = payload.get("role")
                except Exception:
                    # Endpoint dependency will emit strict 401 when auth is required.
                    pass

        return await call_next(request)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a correlation request ID and measure response latency."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming_id = request.headers.get("X-Request-ID")
        request_id = incoming_id.strip() if incoming_id else str(uuid.uuid4())
        token = request_id_ctx.set(request_id)
        start = time.perf_counter()

        try:
            response = await call_next(request)
        finally:
            duration_ms = (time.perf_counter() - start) * 1000.0
            request_id_ctx.reset(token)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"

        endpoint_label = request.url.path
        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            endpoint=endpoint_label,
            status=str(response.status_code),
        ).inc()
        HTTP_REQUEST_DURATION.labels(
            method=request.method,
            endpoint=endpoint_label,
        ).observe(max(0.0, duration_ms / 1000.0))

        logger.info(
            "%s %s -> %s (%.2f ms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
