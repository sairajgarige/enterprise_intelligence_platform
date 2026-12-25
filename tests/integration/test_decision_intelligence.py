"""Integration tests for Phase 8 Root Cause Analysis and HiGHS LP Decision Intelligence."""

from __future__ import annotations

from fastapi.testclient import TestClient

STRONG_PASSWORD = "StrongPassword!123"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_org(client: TestClient, email: str, org_name: str) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": f"Manager {org_name}",
            "password": STRONG_PASSWORD,
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_rca_report_distinguishes_correlation_and_causation(api_client: TestClient) -> None:
    org = _register_org(api_client, "rca@example.com", "RCA Org")
    headers = _auth(org["access_token"])

    kpis = api_client.get("/api/v1/decision/kpis", headers=headers)
    assert kpis.status_code == 200
    assert kpis.json()["tickets"] == 0

    resp = api_client.post(
        "/api/v1/decision/rca",
        json={
            "problem_statement": "Investigate team delivery delays and rising payment tickets.",
            "include_documents": False,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data["supporting_data"]["correlations"]) >= 5
    assert len(data["supporting_data"]["hypothesis_tests"]) >= 5
    assert "not" in data["evidence_hierarchy"]["causal_evidence"].lower() or "insufficient" in data["evidence_hierarchy"]["causal_evidence"].lower()
    assert data["confidence_and_uncertainty"]["key_limitations"]


def test_lp_staffing_optimizer_and_scenarios(api_client: TestClient) -> None:
    org = _register_org(api_client, "opt@example.com", "Opt Org")
    headers = _auth(org["access_token"])

    resp = api_client.post(
        "/api/v1/decision/staffing-optimize",
        json={
            "payment_share_pct": 18.0,
            "technical_share_pct": 47.0,
            "tickets_per_agent_per_day": 120.0,
            "working_days_per_month": 22,
            "monthly_cost_per_agent_usd": 5500.0,
            "budget_ceiling_usd": 950000.0,
            "current_payment_staff": 12,
            "target_sla_utilization": 0.85,
            "forecast_horizon_days": 30,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["forecast_summary"]["total_forecast_tickets"] > 0
    assert data["recommended_payment_staff"] >= 1
    assert len(data["scenarios"]) == 3
    assert data["verdict"]
    assert data["assumptions"]["note"]
