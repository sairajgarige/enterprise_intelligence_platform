"""Integration test verifying Alembic upgrade and downgrade round-trip."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "backend" / "alembic.ini"
ALEMBIC_DIR = PROJECT_ROOT / "backend" / "alembic"


def test_alembic_upgrade_and_downgrade_cycle(tmp_path: Path) -> None:
    db_path = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_path.as_posix()}"

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(ALEMBIC_DIR))
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")

    engine = create_engine(db_url)
    tables_after_upgrade = set(inspect(engine).get_table_names())
    expected = {
        "organizations",
        "users",
        "documents",
        "conversations",
        "messages",
        "model_registry",
        "predictions",
        "workflow_executions",
        "audit_logs",
        "refresh_tokens",
        "password_reset_tokens",
        "organization_invitations",
        "document_chunks",
        "customer_tickets",
        "anomaly_alerts",
    }
    assert expected.issubset(tables_after_upgrade)

    command.downgrade(cfg, "base")
    tables_after_downgrade = set(inspect(engine).get_table_names())
    assert expected.isdisjoint(tables_after_downgrade)
    engine.dispose()
