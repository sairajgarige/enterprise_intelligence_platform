"""SQLAlchemy engine and session lifecycle management."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def create_db_engine(settings: Settings) -> Engine:
    """Create a configured SQLAlchemy Engine for PostgreSQL or SQLite."""
    engine_kwargs: dict[str, Any] = {
        "echo": settings.db_echo,
        "future": True,
    }

    if settings.is_sqlite:
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs.update(
            {
                "pool_size": settings.db_pool_size,
                "max_overflow": settings.db_max_overflow,
                "pool_pre_ping": settings.db_pool_pre_ping,
            }
        )

    engine = create_engine(settings.database_url, **engine_kwargs)

    if settings.is_sqlite:
        # Enforce foreign key constraints in SQLite for parity with PostgreSQL.
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def init_db_engine(settings: Settings | None = None) -> Engine:
    """Initialize global engine and session factory."""
    global _engine, _session_factory
    cfg = settings or get_settings()
    _engine = create_db_engine(cfg)
    _session_factory = sessionmaker(
        bind=_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    logger.info("Initialized SQLAlchemy engine for backend '%s'", cfg.database_backend)
    return _engine


def get_engine() -> Engine:
    """Return active Engine, initializing lazily if needed."""
    global _engine
    if _engine is None:
        return init_db_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return active sessionmaker, initializing lazily if needed."""
    global _session_factory
    if _session_factory is None:
        init_db_engine()
    assert _session_factory is not None
    return _session_factory


def dispose_db_engine() -> None:
    """Dispose global engine connections on shutdown."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
        logger.info("Disposed SQLAlchemy engine connection pool")
    _engine = None
    _session_factory = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a transactional database session."""
    session = get_session_factory()()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_database_connection() -> tuple[bool, str | None]:
    """Verify database connectivity using a lightweight SELECT 1 probe."""
    try:
        engine = get_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, None
    except Exception as exc:  # pragma: no cover - defensive connectivity probe
        logger.warning("Database health check failed: %s", exc.__class__.__name__)
        return False, exc.__class__.__name__
