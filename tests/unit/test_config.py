"""Unit tests for environment-based configuration validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_prefix_normalization() -> None:
    cfg = Settings(api_v1_prefix="api/v1/")
    assert cfg.api_v1_prefix == "/api/v1"


def test_cors_origins_parsing() -> None:
    cfg = Settings(backend_cors_origins="http://localhost:5173, http://localhost:3000 ,")
    assert cfg.cors_origins_list == ["http://localhost:5173", "http://localhost:3000"]


def test_database_backend_hides_credentials() -> None:
    cfg = Settings(database_url="postgresql+psycopg2://secretuser:secretpass@db:5432/eip")
    assert cfg.database_backend == "postgresql"
    assert "secretpass" not in cfg.database_backend
    assert not cfg.is_sqlite


def test_production_rejects_empty_or_placeholder_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production", secret_key="")

    with pytest.raises(ValidationError):
        Settings(environment="production", secret_key="CHANGE_ME_TO_SOMETHING")


def test_production_accepts_strong_secret() -> None:
    cfg = Settings(
        environment="production",
        secret_key="a-valid-long-random-secret-value",
        cookie_secure=True,
        expose_dev_tokens=False,
    )
    assert cfg.environment == "production"


def test_production_rejects_insecure_dev_flags() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            secret_key="a-valid-long-random-secret-value",
            cookie_secure=False,
        )
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            secret_key="a-valid-long-random-secret-value",
            cookie_secure=True,
            expose_dev_tokens=True,
        )
