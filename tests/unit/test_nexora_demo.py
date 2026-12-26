"""End-to-end tests for Nexora Technologies Pvt. Ltd. demo company & RBAC isolation."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.base import Base
from app.db.session import get_engine, get_session_factory
from app.main import create_application
from app.services.demo_seed import seed_nexora_demo


@pytest.fixture()
def demo_client(tmp_path: Path):
    db_file = tmp_path / "nexora_test.db"
    storage_dir = tmp_path / "storage"
    settings = Settings(
        environment="test",
        secret_key="test-secret-key-nexora-demo-isolation-check",
        database_url=f"sqlite:///{db_file.as_posix()}",
        upload_storage_dir=str(storage_dir),
        rate_limit_enabled=False,
        demo_mode_enabled=True,
        demo_user_password="TestDemoPassword!2026",
        hf_local_files_only=True,
    )
    app = create_application(settings)
    with TestClient(app) as client:
        Base.metadata.create_all(bind=get_engine())
        seed_result = seed_nexora_demo(get_session_factory(), settings, index_embeddings=False)
        assert seed_result["users_created"] == 7
        assert seed_result["documents_created"] == 19
        assert seed_result["tickets_created"] == 80
        assert seed_result["anomalies_created"] >= 2
        yield client, settings


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_demo_accounts_and_all_seven_logins(demo_client) -> None:
    client, settings = demo_client
    cat = client.get("/api/v1/demo/accounts")
    assert cat.status_code == 200
    body = cat.json()
    assert body["enabled"] is True
    assert len(body["accounts"]) == 7

    for acct in body["accounts"]:
        headers = _login(client, acct["email"], settings.demo_user_password)
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["role"] == acct["role"]
        assert me.json()["organization"]["slug"] == "nexora-demo"


def test_demo_rbac_and_document_isolation(demo_client) -> None:
    client, settings = demo_client
    pw = settings.demo_user_password

    hr_headers = _login(client, "priya@nexora-demo.example", pw)
    assert client.get("/api/v1/demo/datasets/employees", headers=hr_headers).status_code == 200
    assert client.get("/api/v1/demo/datasets/sales", headers=hr_headers).status_code == 403
    assert client.get("/api/v1/demo/datasets/budgets", headers=hr_headers).status_code == 403
    assert client.get("/api/v1/demo/stats", headers=hr_headers).status_code == 403

    hr_overview = client.get("/api/v1/demo/overview", headers=hr_headers).json()
    assert hr_overview["hr"] is not None
    assert hr_overview["sales"] is None
    assert hr_overview["finance"] is None

    emp_headers = _login(client, "employee@nexora-demo.example", pw)
    for restricted in ("employees", "sales", "budgets", "expenses", "tickets", "server_logs", "incidents"):
        assert client.get(f"/api/v1/demo/datasets/{restricted}", headers=emp_headers).status_code == 403
    assert client.get("/api/v1/users", headers=emp_headers).status_code == 403

    it_headers = _login(client, "kiran@nexora-demo.example", pw)
    it_ov = client.get("/api/v1/demo/overview", headers=it_headers).json()
    assert it_ov["it_ops"] is not None
    assert it_ov["it_ops"]["open_anomaly_count"] >= 2
    assert it_ov["hr"] is None
    assert it_ov["finance"] is None
    assert client.get("/api/v1/demo/datasets/employees", headers=it_headers).status_code == 403

    admin_headers = _login(client, "admin@nexora-demo.example", pw)
    stats = client.get("/api/v1/demo/stats", headers=admin_headers)
    assert stats.status_code == 200
    assert stats.json()["documents"] == 19
    assert stats.json()["tickets"] == 80


def test_cross_organization_isolation_from_demo_data(demo_client) -> None:
    client, _ = demo_client
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "founder@othercorp.example",
            "full_name": "Other Founder",
            "password": "StrongPassword!123",
            "organization_name": "OtherCorp Real Tenant",
        },
    )
    assert reg.status_code == 201
    other_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert client.get("/api/v1/demo/overview", headers=other_headers).status_code == 404
    docs = client.get("/api/v1/documents", headers=other_headers)
    assert docs.status_code == 200
    assert docs.json() == []


def test_demo_seeder_is_idempotent(demo_client) -> None:
    _, settings = demo_client
    second = seed_nexora_demo(get_session_factory(), settings, index_embeddings=False)
    assert second["users_created"] == 0
    assert second["documents_created"] == 0
    assert second["tickets_created"] == 0
    assert second["anomalies_created"] == 0
