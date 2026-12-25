"""Integration tests verifying trained ML catalog, inference APIs, SHAP, and RBAC isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from ml_engine.inference.predictor import load_model_catalog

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


def test_model_catalog_contains_all_five_trained_tasks() -> None:
    catalog = load_model_catalog()
    expected = {
        "business_classification",
        "project_delay_prediction",
        "project_productivity_regression",
        "sales_forecasting",
        "support_workload_forecasting",
    }
    assert expected.issubset(set(catalog["models"].keys()))
    for task_key in expected:
        entry = catalog["models"][task_key]
        assert entry["mlflow_run_id"]
        assert entry["dataset"]["license"]
        assert entry["dataset"]["version"]
        assert len(entry["comparisons"]) >= 3


def test_ml_apis_inference_shap_forecast_and_tenant_isolation(api_client: TestClient) -> None:
    org_a = _register_org(api_client, "ml-a@example.com", "ML Org A")
    org_b = _register_org(api_client, "ml-b@example.com", "ML Org B")
    headers_a = _auth(org_a["access_token"])
    headers_b = _auth(org_b["access_token"])

    # Unauthenticated requests blocked.
    assert api_client.get("/api/v1/ml/models").status_code == 401

    # Model metrics catalog accessible to authenticated org_admin.
    models_resp = api_client.get("/api/v1/ml/models", headers=headers_a)
    assert models_resp.status_code == 200
    models = models_resp.json()["models"]
    sample_cls = models["business_classification"]["sample_input"]
    sample_reg = models["project_productivity_regression"]["sample_input"]

    # Real classification inference + SHAP.
    cls_resp = api_client.post(
        "/api/v1/ml/predict/classification",
        json={"task_key": "business_classification", "features": sample_cls},
        headers=headers_a,
    )
    assert cls_resp.status_code == 200, cls_resp.text
    cls_data = cls_resp.json()
    assert 0.0 <= cls_data["positive_probability"] <= 1.0
    assert 0.0 <= cls_data["confidence_score"] <= 1.0
    assert len(cls_data["explanation"]["contributions"]) > 0

    # Real regression inference + SHAP.
    reg_resp = api_client.post(
        "/api/v1/ml/predict/regression",
        json={"task_key": "project_productivity_regression", "features": sample_reg},
        headers=headers_a,
    )
    assert reg_resp.status_code == 200, reg_resp.text
    reg_data = reg_resp.json()
    assert 0.0 <= reg_data["predicted_value"] <= 1.5

    # Real sales & support workload forecasts.
    for fc_key, horizon in [("sales_forecasting", 6), ("support_workload_forecasting", 14)]:
        fc_resp = api_client.post(
            "/api/v1/ml/forecast",
            json={"task_key": fc_key, "horizon": horizon},
            headers=headers_a,
        )
        assert fc_resp.status_code == 200, fc_resp.text
        fc_data = fc_resp.json()
        assert len(fc_data["forecast"]) == horizon
        assert len(fc_data["history"]) > 0
        assert len(fc_data["backtest"]) > 0

    # Prediction history isolated per organization.
    hist_a = api_client.get("/api/v1/ml/predictions", headers=headers_a)
    assert hist_a.status_code == 200
    assert len(hist_a.json()) == 4

    hist_b = api_client.get("/api/v1/ml/predictions", headers=headers_b)
    assert hist_b.status_code == 200
    assert hist_b.json() == []
