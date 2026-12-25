"""Integration tests for FastAPI root, health, and system metadata endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_root_endpoint(api_client: TestClient) -> None:
    response = api_client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["health"] == "/api/v1/health"
    assert payload["docs"] == "/docs"
    assert "X-Request-ID" in response.headers
    assert "X-Process-Time-Ms" in response.headers


def test_health_endpoint_returns_database_up(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["dependencies"]["database"]["status"] == "up"
    assert payload["dependencies"]["database"]["backend"] == "sqlite"
    assert payload["dependencies"]["redis"]["status"] == "not_configured"


def test_liveness_and_readiness_probes(api_client: TestClient) -> None:
    live = api_client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "alive"

    ready = api_client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["dependencies"]["database"]["status"] == "up"


def test_system_info_exposes_schema_without_secrets(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/system/info")
    assert response.status_code == 200
    payload = response.json()
    assert payload["api_version"] == "v1"
    assert payload["implemented_phase"] == 10
    assert payload["modules_status"]["mlops_monitoring"] == "ready"
    assert "organizations" in payload["registered_tables"]
    assert "document_chunks" in payload["registered_tables"]
    assert "customer_tickets" in payload["registered_tables"]
    assert "anomaly_alerts" in payload["registered_tables"]
    assert "audit_logs" in payload["registered_tables"]
    assert "secret_key" not in payload
    assert payload["modules_status"]["anomaly_detection"] == "ready"
    assert payload["modules_status"]["agent_workflows"] == "ready"
    assert payload["modules_status"]["decision_intelligence"] == "ready"


def test_centralized_404_error_envelope(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "HTTP_404"
    assert body["error"]["request_id"]
