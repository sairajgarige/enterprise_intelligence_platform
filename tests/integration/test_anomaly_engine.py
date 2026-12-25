"""Integration tests for Phase 6 anomaly detection, NAB benchmark, and alert lifecycle."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.services.anomaly_service import get_anomaly_catalog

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


def test_anomaly_catalog_benchmarks_all_five_algorithms() -> None:
    catalog = get_anomaly_catalog()
    for key in ("nab_ec2_cpu", "nab_rds_cpu"):
        entry = catalog["datasets"][key]
        algos = {c["algorithm"] for c in entry["comparisons"]}
        assert {
            "statistical_zscore",
            "isolation_forest",
            "local_outlier_factor",
            "one_class_svm",
            "pytorch_autoencoder",
        }.issubset(algos)


def test_detect_alerts_investigation_and_tenant_isolation(api_client: TestClient) -> None:
    org_a = _register_org(api_client, "anom-a@example.com", "Anomaly Org A")
    org_b = _register_org(api_client, "anom-b@example.com", "Anomaly Org B")
    ha = _auth(org_a["access_token"])
    hb = _auth(org_b["access_token"])

    # Explicitly labeled supplementary synthetic spike test series.
    base_time = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    points = []
    for i in range(40):
        val = 30.0 + (i % 3) * 0.5
        if i == 35:
            val = 98.5  # clear injected operational spike
        points.append({
            "timestamp": (base_time + timedelta(minutes=5 * i)).isoformat(),
            "value": val,
        })

    detect = api_client.post(
        "/api/v1/anomalies/detect",
        json={
            "metric_name": "synthetic_api_latency_test",
            "points": points,
            "algorithm": "isolation_forest",
            "threshold": 0.72,
            "create_alerts": True,
        },
        headers=ha,
    )
    assert detect.status_code == 200, detect.text
    body = detect.json()
    assert body["anomaly_count"] >= 1
    assert len(body["created_alert_ids"]) >= 1
    alert_id = body["created_alert_ids"][0]

    # Acknowledge and add investigation note.
    ack = api_client.patch(
        f"/api/v1/anomalies/alerts/{alert_id}",
        json={"status": "acknowledged", "note": "Investigating sudden CPU spike."},
        headers=ha,
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "acknowledged"
    assert ack.json()["acknowledged_at"] is not None
    assert len(ack.json()["investigation_notes"]) == 1

    # Cross-org access blocked.
    assert (
        api_client.patch(
            f"/api/v1/anomalies/alerts/{alert_id}",
            json={"status": "resolved"},
            headers=hb,
        ).status_code
        == 403
    )
    assert api_client.get("/api/v1/anomalies/alerts", headers=hb).json() == []

    # Resolve alert.
    res = api_client.patch(
        f"/api/v1/anomalies/alerts/{alert_id}",
        json={"status": "resolved", "note": "Scaled worker pool."},
        headers=ha,
    )
    assert res.status_code == 200
    assert res.json()["status"] == "resolved"
    assert res.json()["resolved_at"] is not None
