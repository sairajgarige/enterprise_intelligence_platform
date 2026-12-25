"""Integration tests covering authentication, token rotation, reset, and rate limiting."""

from __future__ import annotations

import uuid
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.security import create_access_token
from app.db.session import get_session_factory
from app.models.audit_log import AuditLog
from app.models.user import User

STRONG_PASSWORD = "StrongPassword!123"


def _register_org(client: TestClient, email: str, org_name: str, password: str = STRONG_PASSWORD) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": f"Admin of {org_name}",
            "password": password,
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_register_hashes_password_with_argon2_and_rejects_duplicates(api_client: TestClient) -> None:
    data = _register_org(api_client, "alice@acme.example", "Acme Corp")
    assert data["user"]["role"] == "org_admin"
    assert data["user"]["organization"]["name"] == "Acme Corp"
    assert data["access_token"]
    assert data["refresh_token"]

    # Password in database must be Argon2id, never plaintext.
    with get_session_factory()() as session:
        db_user = session.scalar(select(User).where(User.email == "alice@acme.example"))
        assert db_user is not None
        assert db_user.hashed_password.startswith("$argon2")
        assert STRONG_PASSWORD not in db_user.hashed_password

    # Duplicate email rejected.
    dup = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@acme.example",
            "full_name": "Duplicate",
            "password": STRONG_PASSWORD,
            "organization_name": "Other Corp",
        },
    )
    assert dup.status_code == 409

    # Weak password rejected.
    weak = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@acme.example",
            "full_name": "Weak Pass",
            "password": "weak",
            "organization_name": "Weak Corp",
        },
    )
    assert weak.status_code == 422


def test_valid_and_invalid_login(api_client: TestClient) -> None:
    _register_org(api_client, "bob@acme.example", "Bob Corp")

    ok = api_client.post(
        "/api/v1/auth/login",
        json={"email": "bob@acme.example", "password": STRONG_PASSWORD},
    )
    assert ok.status_code == 200
    token = ok.json()["access_token"]

    me = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "bob@acme.example"
    assert "users:invite" in me.json()["permissions"]

    bad = api_client.post(
        "/api/v1/auth/login",
        json={"email": "bob@acme.example", "password": "WrongPassword!1"},
    )
    assert bad.status_code == 401

    with get_session_factory()() as session:
        failed_audit = session.scalar(
            select(AuditLog).where(AuditLog.action == "auth.login_failed")
        )
        assert failed_audit is not None
        assert failed_audit.outcome == "failure"


def test_unauthorized_and_expired_tokens(api_client: TestClient, test_settings: Settings) -> None:
    # Missing Authorization header.
    assert api_client.get("/api/v1/auth/me").status_code == 401

    # Tampered token.
    assert (
        api_client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code
        == 401
    )

    # Expired access token.
    reg = _register_org(api_client, "exp@acme.example", "Exp Corp")
    expired_token, _ = create_access_token(
        user_id=uuid.UUID(reg["user"]["id"]),
        organization_id=uuid.UUID(reg["user"]["organization_id"]),
        role="org_admin",
        token_version=0,
        settings=test_settings,
        expires_delta=timedelta(seconds=-10),
    )
    resp = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert resp.status_code == 401
    assert "expired" in resp.json()["error"]["message"].lower()


def test_refresh_token_rotation_and_reuse_detection(api_client: TestClient) -> None:
    reg = _register_org(api_client, "rotate@acme.example", "Rotate Corp")
    rt1 = reg["refresh_token"]

    # First rotation succeeds and yields a new refresh token.
    r2 = api_client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert r2.status_code == 200
    rt2 = r2.json()["refresh_token"]
    assert rt2 != rt1

    # Replaying revoked rt1 triggers reuse detection and revokes the entire family (including rt2).
    replay = api_client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert replay.status_code == 401
    assert "reuse" in replay.json()["error"]["message"].lower()

    # rt2 is now also revoked.
    after_reuse = api_client.post("/api/v1/auth/refresh", json={"refresh_token": rt2})
    assert after_reuse.status_code == 401

    with get_session_factory()() as session:
        reuse_log = session.scalar(
            select(AuditLog).where(AuditLog.action == "auth.refresh_token_reuse_detected")
        )
        assert reuse_log is not None
        assert reuse_log.outcome == "denied"


def test_logout_all_invalidates_access_and_refresh_tokens(api_client: TestClient) -> None:
    reg = _register_org(api_client, "logout@acme.example", "Logout Corp")
    access = reg["access_token"]
    refresh = reg["refresh_token"]

    out = api_client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh, "revoke_all": True},
        headers={"Authorization": f"Bearer {access}"},
    )
    assert out.status_code == 200

    # Both access token and refresh token are immediately invalid.
    assert api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"}).status_code == 401
    assert api_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401


def test_password_reset_workflow(api_client: TestClient) -> None:
    reg = _register_org(api_client, "reset@acme.example", "Reset Corp")
    old_access = reg["access_token"]

    # Unknown email returns generic 200 with no token (anti-enumeration).
    unknown = api_client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "nobody@acme.example"},
    )
    assert unknown.status_code == 200
    assert unknown.json()["dev_reset_token"] is None

    # Valid email receives dev token (enabled strictly in test/dev settings).
    req = api_client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "reset@acme.example"},
    )
    assert req.status_code == 200
    reset_token = req.json()["dev_reset_token"]
    assert reset_token

    new_password = "NewSecurePassword!456"
    confirm = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": new_password},
    )
    assert confirm.status_code == 200

    # Reset token cannot be reused.
    reuse = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "AnotherPassword!789"},
    )
    assert reuse.status_code == 400

    # Old access token and old password no longer work.
    assert (
        api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 401
    )
    assert (
        api_client.post(
            "/api/v1/auth/login",
            json={"email": "reset@acme.example", "password": STRONG_PASSWORD},
        ).status_code
        == 401
    )

    # New password works.
    login_new = api_client.post(
        "/api/v1/auth/login",
        json={"email": "reset@acme.example", "password": new_password},
    )
    assert login_new.status_code == 200


def test_rate_limiting_blocks_burst_login_attempts(api_client: TestClient) -> None:
    # Tight limit specifically for this test.
    api_client.app.state.settings.rate_limit_auth_requests = 3  # type: ignore[union-attr]
    api_client.app.state.settings.rate_limit_auth_window_seconds = 60  # type: ignore[union-attr]

    for _ in range(3):
        resp = api_client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "BadPassword!1"},
        )
        assert resp.status_code == 401

    limited = api_client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "BadPassword!1"},
    )
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
