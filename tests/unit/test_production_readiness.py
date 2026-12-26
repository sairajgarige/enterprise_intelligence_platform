"""Production readiness checks: root /health, S3/R2 config guards, cookie SameSite, demo off in prod."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_application


def test_root_health_endpoint_ok(tmp_path: Path) -> None:
    db_file = tmp_path / "health_test.db"
    settings = Settings(
        environment="test",
        secret_key="test-secret-key-for-health-endpoint-validation",
        database_url=f"sqlite:///{db_file.as_posix()}",
        rate_limit_enabled=False,
    )
    app = create_application(settings)
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["database"] == "up"
        assert body["storage_backend"] == "local"


def test_production_settings_enforce_security_guards() -> None:
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(environment="production", secret_key="", cookie_secure=True)

    with pytest.raises(ValueError, match="COOKIE_SECURE"):
        Settings(
            environment="production",
            secret_key="a-real-strong-secret-key-for-test-only",
            cookie_secure=False,
        )

    with pytest.raises(ValueError, match="S3_BUCKET"):
        Settings(
            environment="production",
            secret_key="a-real-strong-secret-key-for-test-only",
            cookie_secure=True,
            storage_backend="s3",
            s3_bucket="",
        )

    with pytest.raises(ValueError, match="COOKIE_SECURE"):
        Settings(
            environment="development",
            cookie_samesite="none",
            cookie_secure=False,
        )


def test_demo_accounts_disabled_in_production(tmp_path: Path) -> None:
    db_file = tmp_path / "prod_demo_off.db"
    settings = Settings(
        environment="production",
        secret_key="a-real-strong-production-test-secret-key",
        database_url=f"sqlite:///{db_file.as_posix()}",
        cookie_secure=True,
        cookie_samesite="none",
        expose_dev_tokens=False,
        demo_mode_enabled=True,  # Even if accidentally left True, prod MUST disable public demo creds!
        rate_limit_enabled=False,
    )
    app = create_application(settings)
    with TestClient(app) as client:
        resp = client.get("/api/v1/demo/accounts")
        assert resp.status_code == 200
        data = resp.json()
        assert data["enabled"] is False
        assert data["accounts"] == []
        assert "demo_password" not in data


def test_database_url_normalizes_neon_schemes() -> None:
    s1 = Settings(environment="test", database_url="postgres://u:p@ep-test.neon.tech/db?sslmode=require")
    s2 = Settings(environment="test", database_url="postgresql://u:p@ep-test.neon.tech/db?sslmode=require")
    assert s1.database_url == "postgresql+psycopg2://u:p@ep-test.neon.tech/db?sslmode=require"
    assert s2.database_url == "postgresql+psycopg2://u:p@ep-test.neon.tech/db?sslmode=require"
