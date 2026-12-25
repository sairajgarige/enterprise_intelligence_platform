"""Shared pytest fixtures using isolated temporary SQLite databases."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app import models as _models  # noqa: F401
from app.core.config import Settings, get_settings
from app.core.rate_limiter import get_rate_limiter
from app.db.base import Base
from app.db.session import dispose_db_engine, init_db_engine
from app.main import create_application


@pytest.fixture()
def temp_db_url(tmp_path: Path) -> str:
    """Provide a unique temporary SQLite file URL per test."""
    db_file = tmp_path / "test_platform.db"
    return f"sqlite:///{db_file.as_posix()}"


@pytest.fixture()
def test_settings(temp_db_url: str, tmp_path: Path) -> Settings:
    """Return isolated test settings with no external Redis dependency."""
    return Settings(
        environment="test",
        debug=True,
        log_level="WARNING",
        database_url=temp_db_url,
        redis_url="",
        secret_key="test-only-secret-key-with-sufficient-entropy-32b",
        expose_dev_tokens=True,
        cookie_secure=False,
        rate_limit_enabled=True,
        rate_limit_auth_requests=50,
        rate_limit_auth_window_seconds=60,
        upload_storage_dir=str(tmp_path / "storage"),
        hf_local_files_only=True,
        llm_provider="local_hf",
        llm_model_name="google/flan-t5-base",
        embedding_model_name="sentence-transformers/all-MiniLM-L6-v2",
        reranker_model_name="cross-encoder/ms-marco-TinyBERT-L-2-v2",
        reranker_enabled=True,
    )


@pytest.fixture()
def db_session(temp_db_url: str) -> Generator[Session, None, None]:
    """Create all schema tables and yield an isolated SQLAlchemy session."""
    engine = create_engine(temp_db_url, connect_args={"check_same_thread": False}, future=True)

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    session_local = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = session_local()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def api_client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient wired to isolated test settings and database."""
    get_rate_limiter().reset()
    get_settings.cache_clear()
    engine = init_db_engine(test_settings)
    Base.metadata.create_all(bind=engine)

    app = create_application(test_settings)
    from app.api.deps import get_app_settings

    app.dependency_overrides[get_app_settings] = lambda: test_settings

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    dispose_db_engine()
    get_settings.cache_clear()
    get_rate_limiter().reset()
