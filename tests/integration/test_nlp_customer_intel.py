"""Integration tests for Phase 5 Customer Intelligence & NLP APIs and evaluation catalog."""

from __future__ import annotations

from fastapi.testclient import TestClient

from nlp_engine.pipelines.customer_analyzer import (
    detect_emerging_complaints,
    extract_entities,
    load_nlp_catalog,
)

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


def test_nlp_catalog_has_macro_f1_and_confusion_matrices() -> None:
    catalog = load_nlp_catalog()
    sent_3 = catalog["sentiment"]["three_class_comparisons"][0]["metrics"]
    assert "macro_f1" in sent_3
    assert "confusion_matrix" in sent_3
    assert len(sent_3["confusion_matrix"]) == 3

    cat_metrics = catalog["ticket_category"]["comparisons"][0]["metrics"]
    assert "macro_f1" in cat_metrics
    assert len(cat_metrics["labels"]) == 6

    assert catalog["intent_detection"]["num_intents"] == 27
    assert catalog["topics"]["num_topics"] == 6


def test_ner_and_emerging_complaint_detection() -> None:
    ents = extract_entities(
        "Invoice INV-90421 charged $450.00 to billing@acme.example on 2026-11-12 for ORD-12345."
    )
    types = {e["type"] for e in ents}
    assert {"INVOICE_ID", "MONEY", "EMAIL", "DATE", "ORDER_ID"}.issubset(types)

    alerts = detect_emerging_complaints(
        recent_labels=["Payment Problems", "Payment Problems", "Payment Problems", "Technical Issues"],
        baseline_labels=["Technical Issues", "Technical Issues", "Technical Issues", "Payment Problems"],
    )
    assert len(alerts) == 1
    assert alerts[0]["label"] == "Payment Problems"
    assert alerts[0]["growth_factor"] > 1.5


def test_ticket_analysis_priority_confirmation_analytics_and_isolation(api_client: TestClient) -> None:
    org_a = _register_org(api_client, "nlp-a@example.com", "NLP Org A")
    org_b = _register_org(api_client, "nlp-b@example.com", "NLP Org B")
    ha = _auth(org_a["access_token"])
    hb = _auth(org_b["access_token"])

    # Standalone sentiment & classification endpoints.
    sent = api_client.post(
        "/api/v1/nlp/sentiment",
        json={"text": "Terrible service, the payment failed twice and nobody replied!"},
        headers=ha,
    )
    assert sent.status_code == 200
    assert sent.json()["sentiment"] == "negative"

    cat = api_client.post(
        "/api/v1/nlp/classify",
        json={"text": "My credit card invoice was charged twice for my subscription."},
        headers=ha,
    )
    assert cat.status_code == 200
    assert cat.json()["category"]

    # Full ticket analysis & persistence.
    analyze = api_client.post(
        "/api/v1/nlp/tickets/analyze",
        json={
            "subject": "Urgent: Production outage and failed billing INV-88123",
            "body": "Our team is completely blocked! The dashboard crashed immediately after paying $299.00 on INV-88123.",
            "channel": "email",
            "ticket_type": "Incident",
            "persist": True,
            "use_llm_summary": True,
        },
        headers=ha,
    )
    assert analyze.status_code == 200, analyze.text
    ticket = analyze.json()
    ticket_id = ticket["id"]
    assert ticket_id
    assert ticket["predicted_priority"] in ("low", "medium", "high")
    assert ticket["confirmed_priority"] is None
    assert ticket["summary"]
    assert any(e["type"] == "INVOICE_ID" for e in ticket["entities_json"])

    # Confirm business priority without mutating predicted_priority.
    orig_pred = ticket["predicted_priority"]
    conf = api_client.patch(
        f"/api/v1/nlp/tickets/{ticket_id}/confirm-priority",
        json={"confirmed_priority": "high"},
        headers=ha,
    )
    assert conf.status_code == 200
    assert conf.json()["confirmed_priority"] == "high"
    assert conf.json()["predicted_priority"] == orig_pred

    # Cross-org isolation on confirming priority & analytics.
    assert (
        api_client.patch(
            f"/api/v1/nlp/tickets/{ticket_id}/confirm-priority",
            json={"confirmed_priority": "low"},
            headers=hb,
        ).status_code
        == 403
    )

    analytics_a = api_client.get("/api/v1/nlp/analytics", headers=ha).json()
    assert analytics_a["total_tickets"] == 1
    assert analytics_a["confirmed_priority_distribution"]["high"] == 1

    analytics_b = api_client.get("/api/v1/nlp/analytics", headers=hb).json()
    assert analytics_b["total_tickets"] == 0
