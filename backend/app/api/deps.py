"""Shared FastAPI dependencies for settings, DB sessions, authentication, and RBAC."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Generator

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.permissions import Permission, has_permission
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.organization import Organization
from app.models.user import User
from app.services.audit_service import record_audit_event

bearer_scheme = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    """Provide runtime application settings scoped to the active app instance."""
    return getattr(request.app.state, "settings", None) or get_settings()


def get_db_session() -> Generator[Session, None, None]:
    """Provide a request-scoped SQLAlchemy session."""
    yield from get_db()


def get_client_meta(request: Request) -> tuple[str | None, str | None]:
    """Extract client IP address and User-Agent header for audit records."""
    forwarded = request.headers.get("X-Forwarded-For")
    ip_address = forwarded.split(",")[0].strip() if forwarded else (
        request.client.host if request.client else None
    )
    user_agent = request.headers.get("User-Agent")
    return ip_address, user_agent


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> User:
    """Authenticate Bearer JWT and verify active user, organization, and token_version."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing or invalid Authorization header.")

    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = uuid.UUID(str(payload["sub"]))
        token_org_id = uuid.UUID(str(payload["org_id"]))
        token_version = int(payload.get("tv", 0))
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Access token has expired.") from exc
    except (jwt.InvalidTokenError, ValueError, KeyError) as exc:
        raise UnauthorizedError("Invalid authentication token.") from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("Authenticated user is inactive or no longer exists.")

    if user.token_version != token_version:
        raise UnauthorizedError("Session has been invalidated. Please sign in again.")

    if user.organization_id != token_org_id:
        raise UnauthorizedError("Token organization context mismatch.")

    org = db.get(Organization, user.organization_id)
    if org is None or not org.is_active:
        raise UnauthorizedError("Organization is inactive.")

    request.state.user_id = str(user.id)
    request.state.organization_id = str(user.organization_id)
    request.state.user_role = user.role
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> User | None:
    """Return authenticated user when a valid Bearer token is provided, else None."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = uuid.UUID(str(payload["sub"]))
        token_version = int(payload.get("tv", 0))
    except (jwt.InvalidTokenError, ValueError, KeyError):
        return None

    user = db.get(User, user_id)
    if user is None or not user.is_active or user.token_version != token_version:
        return None
    return user


def require_permissions(*required: Permission) -> Callable[..., User]:
    """Build a FastAPI dependency enforcing one or more granular RBAC permissions."""

    def _checker(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db_session),
    ) -> User:
        missing = [perm.value for perm in required if not has_permission(current_user.role, perm)]
        if missing:
            ip_address, user_agent = get_client_meta(request)
            record_audit_event(
                db,
                action="access.denied",
                resource_type="endpoint",
                resource_id=request.url.path,
                organization_id=current_user.organization_id,
                actor_id=current_user.id,
                outcome="denied",
                ip_address=ip_address,
                user_agent=user_agent,
                details={"missing_permissions": missing, "role": current_user.role},
                commit=True,
            )
            raise ForbiddenError(
                "You do not have the required permissions for this action.",
                details={"missing_permissions": missing},
            )
        return current_user

    return _checker
