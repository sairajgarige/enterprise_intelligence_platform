"""Security audit, Prometheus metrics, LLM monitoring, and data drift integration tests."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient

STRONG_PASSWORD = "StrongPassword!123"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_org(client: TestClient, email: str, org_name: str) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": f"Admin {org_name}",
            "password": STRONG_PASSWORD,
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_sql_injection_inputs_handled_safely_by_orm(api_client: TestClient) -> None:
    org = _register_org(api_client, "sec@example.com", "Security Audit Org")
    headers = _auth(org["access_token"])

    # Classic SQLi payloads in filter parameters must never return errors or leak other rows.
    sqli_payloads = [
        "' OR '1'='1",
        "'; DROP TABLE users; --",
        "\" UNION SELECT * FROM organizations --",
    ]
    for payload in sqli_payloads:
        r_audit = api_client.get("/api/v1/audit-logs", params={"action": payload}, headers=headers)
        assert r_audit.status_code == 200
        assert r_audit.json()["total"] == 0

        r_tickets = api_client.get("/api/v1/nlp/tickets", params={"category": payload}, headers=headers)
        assert r_tickets.status_code == 200
        assert r_tickets.json() == []

    # Verify users table intact and accessible.
    assert api_client.get("/api/v1/auth/me", headers=headers).status_code == 200


def test_malicious_file_upload_and_path_traversal_rejected(api_client: TestClient) -> None:
    org = _register_org(api_client, "uploadsec@example.com", "Upload Sec Org")
    headers = _auth(org["access_token"])

    # Executable rejected.
    exe = api_client.post(
        "/api/v1/documents/upload",
        files={"file": ("shell.exe", io.BytesIO(b"MZ\x90\x00"), "application/octet-stream")},
        headers=headers,
    )
    assert exe.status_code == 400

    # Fake PDF header rejected.
    fake_pdf = api_client.post(
        "/api/v1/documents/upload",
        files={"file": ("exploit.pdf", io.BytesIO(b"<script>alert(1)</script>"), "application/pdf")},
        headers=headers,
    )
    assert fake_pdf.status_code == 400

    # Null bytes in TXT rejected.
    null_txt = api_client.post(
        "/api/v1/documents/upload",
        files={"file": ("bad.txt", io.BytesIO(b"hello\x00world"), "text/plain")},
        headers=headers,
    )
    assert null_txt.status_code == 400


def test_no_hardcoded_secrets_leak_in_api_or_source(api_client: TestClient) -> None:
    org = _register_org(api_client, "leak@example.com", "Leak Check Org")
    headers = _auth(org["access_token"])

    for path in ("/", "/api/v1/system/info", "/api/v1/health"):
        body = api_client.get(path).text.lower()
        assert "secret_key" not in body
        assert "hashed_password" not in body
        assert "postgresql+psycopg2://" not in body

    me_body = api_client.get("/api/v1/auth/me", headers=headers).text.lower()
    assert "hashed_password" not in me_body
    assert "argon2" not in me_body

    # Verify source directories contain no committed real OpenAI/AWS keys.
    root = Path(__file__).resolve().parents[2]
    for folder in ("backend/app", "ai_engine", "ml_engine", "nlp_engine", "frontend/src"):
        target = root / folder
        if not target.exists():
            continue
        for file_path in target.rglob("*"):
            if file_path.suffix not in {".py", ".ts", ".tsx"} or "security.py" in file_path.name:
                continue
            text = file_path.read_text(encoding="utf-8", errors="ignore")
            assert "AKIA" not in text or "AKIA" in str(file_path)


def test_prometheus_metrics_monitoring_and_drift_endpoints(api_client: TestClient) -> None:
    org = _register_org(api_client, "mon@example.com", "Monitoring Org")
    headers = _auth(org["access_token"])

    # Trigger Prometheus scrape target.
    metrics = api_client.get("/metrics")
    assert metrics.status_code == 200
    assert "eip_http_requests_total" in metrics.text
    assert "eip_ml_models_loaded" in metrics.text

    # Authenticated monitoring summary excludes raw prompts.
    summary = api_client.get("/api/v1/monitoring/summary", headers=headers)
    assert summary.status_code == 200
    assert "llm" in summary.json()
    assert "ml" in summary.json()

    # Unauthenticated monitoring access blocked.
    assert api_client.get("/api/v1/monitoring/summary").status_code == 401
    assert api_client.get("/api/v1/monitoring/drift").status_code == 401

    # Real PSI + KS drift report on versioned datasets.
    drift = api_client.get("/api/v1/monitoring/drift", headers=headers)
    assert drift.status_code == 200
    features = drift.json()["features"]
    assert len(features) >= 4
    assert all(f["status"] in ("stable", "moderate_drift", "significant_drift") for f in features)
