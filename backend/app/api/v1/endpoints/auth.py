"""Authentication endpoints: register, login, refresh rotation, logout, reset, profile."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_settings,
    get_client_meta,
    get_current_user,
    get_db_session,
    get_optional_current_user,
)
from app.core.config import Settings
from app.core.rate_limiter import rate_limit_auth
from app.models.organization import Organization
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    PasswordResetRequestResponse,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    UserProfileResponse,
)
from app.services.auth_service import (
    authenticate_user,
    build_user_profile,
    confirm_password_reset,
    logout_user,
    register_user,
    request_password_reset,
    rotate_refresh_token,
    update_own_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_refresh_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    """Attach refresh token in an HttpOnly cookie scoped to the auth API path."""
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 24 * 3600,
        path=f"{settings.api_v1_prefix}/auth",
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    """Clear the refresh token cookie on logout."""
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path=f"{settings.api_v1_prefix}/auth",
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
    summary="Register a new user (creates organization or accepts invitation)",
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    ip_address, user_agent = get_client_meta(request)
    result = register_user(db, payload, settings, ip_address=ip_address, user_agent=user_agent)
    _set_refresh_cookie(response, result.refresh_token, settings)
    return result


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Authenticate with email and password",
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    ip_address, user_agent = get_client_meta(request)
    result = authenticate_user(db, payload, settings, ip_address=ip_address, user_agent=user_agent)
    _set_refresh_cookie(response, result.refresh_token, settings)
    return result


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Rotate refresh token and issue new access token",
)
def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> AuthTokenResponse:
    ip_address, user_agent = get_client_meta(request)
    raw_token = (
        (payload.refresh_token if payload and payload.refresh_token else None)
        or request.cookies.get(settings.refresh_cookie_name)
        or ""
    )
    result = rotate_refresh_token(
        db,
        raw_token,
        settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    _set_refresh_cookie(response, result.refresh_token, settings)
    return result


@router.post(
    "/logout",
    summary="Revoke active refresh token (or all sessions) and clear cookie",
)
def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    current_user: User | None = Depends(get_optional_current_user),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    ip_address, user_agent = get_client_meta(request)
    raw_token = (
        (payload.refresh_token if payload and payload.refresh_token else None)
        or request.cookies.get(settings.refresh_cookie_name)
    )
    revoke_all = bool(payload.revoke_all) if payload else False
    logout_user(
        db,
        raw_refresh_token=raw_token,
        current_user=current_user,
        revoke_all=revoke_all,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    _clear_refresh_cookie(response, settings)
    return {"message": "Successfully logged out."}


@router.post(
    "/password-reset/request",
    response_model=PasswordResetRequestResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Initiate password reset workflow (non-enumerating)",
)
def password_reset_request(
    payload: PasswordResetRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> PasswordResetRequestResponse:
    ip_address, user_agent = get_client_meta(request)
    return request_password_reset(
        db,
        payload.email,
        settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.post(
    "/password-reset/confirm",
    dependencies=[Depends(rate_limit_auth)],
    summary="Complete password reset using a single-use token",
)
def password_reset_confirm(
    payload: PasswordResetConfirmRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    ip_address, user_agent = get_client_meta(request)
    confirm_password_reset(db, payload, ip_address=ip_address, user_agent=user_agent)
    return {"message": "Password has been updated. Please sign in with your new password."}


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Get current authenticated user profile and permissions",
)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> UserProfileResponse:
    org = db.get(Organization, current_user.organization_id)
    assert org is not None
    return build_user_profile(current_user, org)


@router.patch(
    "/me",
    response_model=UserProfileResponse,
    summary="Update current user's profile or password",
)
def update_me(
    payload: ProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> UserProfileResponse:
    ip_address, user_agent = get_client_meta(request)
    return update_own_profile(
        db,
        current_user,
        payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )
