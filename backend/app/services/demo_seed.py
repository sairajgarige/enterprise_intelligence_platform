"""Idempotent seeder for Nexora Technologies Pvt. Ltd. (DEMO DATA ONLY).

Reuses the existing ORM models, Argon2id hashing, LocalObjectStorage,
`process_document_indexing` RAG pipeline (real `all-MiniLM-L6-v2` embeddings),
`CustomerTicket`, `AnomalyAlert`, `Prediction`, `WorkflowExecution`, and `AuditLog`.
"""

from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.security import hash_password
from app.models.anomaly import AnomalyAlert
from app.models.audit_log import AuditLog
from app.models.customer_ticket import CustomerTicket
from app.models.document import Document
from app.models.organization import Organization
from app.models.prediction import Prediction
from app.models.user import User
from app.models.workflow_execution import WorkflowExecution
from app.services.document_service import (
    create_document_record,
    process_document_indexing,
)
from data_engineering.demo.nexora_datasets import (
    DEMO_ACCOUNTS,
    DEMO_ORG_METADATA,
    DEMO_ORG_NAME,
    DEMO_ORG_SLUG,
    NexoraDatasetBundle,
    generate_nexora_datasets,
)
from data_engineering.demo.nexora_documents import generate_all_nexora_documents

logger = get_logger(__name__)

DEMO_DATA_DIR = _REPO_ROOT / "data_engineering" / "datasets" / "demo_nexora"


def persist_demo_json_datasets(bundle: NexoraDatasetBundle) -> Path:
    """Persist structured Nexora datasets under `data_engineering/datasets/demo_nexora/`."""
    DEMO_DATA_DIR.mkdir(parents=True, exist_ok=True)
    payloads: dict[str, Any] = {
        "employees.json": bundle.employees,
        "customers.json": bundle.customers,
        "sales.json": bundle.sales,
        "expenses.json": bundle.expenses,
        "budgets.json": bundle.budgets,
        "tickets.json": bundle.tickets,
        "server_logs.json": bundle.server_logs,
        "incidents.json": bundle.incidents,
        "summary.json": bundle.summary,
    }
    for name, data in payloads.items():
        (DEMO_DATA_DIR / name).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return DEMO_DATA_DIR


def load_demo_dataset(name: str) -> Any:
    """Load a persisted Nexora JSON dataset, regenerating lazily if missing."""
    path = DEMO_DATA_DIR / f"{name}.json"
    if not path.exists():
        bundle = generate_nexora_datasets()
        persist_demo_json_datasets(bundle)
    return json.loads(path.read_text(encoding="utf-8"))


def _detect_cpu_anomalies(server_logs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run genuine per-server z-score baseline anomaly detection on CPU utilization."""
    by_server: dict[str, list[dict[str, Any]]] = {}
    for row in server_logs:
        by_server.setdefault(row["server_id"], []).append(row)

    detected: list[dict[str, Any]] = []
    for srv_id, rows in by_server.items():
        # Robust baseline from lower 75% of observations so spikes do not mask themselves.
        cpus = sorted(r["cpu_usage_pct"] for r in rows)
        baseline_slice = cpus[: max(1, int(len(cpus) * 0.75))]
        base_mean = mean(baseline_slice)
        base_std = max(2.0, pstdev(baseline_slice))
        low = round(max(0.0, base_mean - 3.0 * base_std), 1)
        high = round(min(100.0, base_mean + 3.0 * base_std), 1)

        # Keep up to the top 3 distinct anomalous timestamps per server for crisp alert triage.
        spikes: list[dict[str, Any]] = []
        for r in rows:
            z = (r["cpu_usage_pct"] - base_mean) / base_std
            if z >= 3.5 and r["cpu_usage_pct"] >= 85.0:
                score = round(min(0.99, z / 8.0), 3)
                severity = "critical" if r["cpu_usage_pct"] >= 96.0 else "high"
                spikes.append(
                    {
                        "metric_name": f"{srv_id}.cpu_usage_pct",
                        "algorithm": "robust_zscore_baseline",
                        "event_timestamp": datetime.fromisoformat(r["timestamp"]),
                        "observed_value": float(r["cpu_usage_pct"]),
                        "expected_baseline": round(base_mean, 1),
                        "expected_low": low,
                        "expected_high": high,
                        "anomaly_score": score,
                        "severity": severity,
                        "supporting_evidence": {
                            "server_id": srv_id,
                            "role": r["role"],
                            "memory_usage_pct": r["memory_usage_pct"],
                            "response_time_ms": r["response_time_ms"],
                            "error_count": r["error_count"],
                            "z_score": round(z, 2),
                            "demo_data": True,
                        },
                    }
                )
        spikes.sort(key=lambda s: -s["observed_value"])
        detected.extend(spikes[:3])
    return detected


def seed_nexora_demo(
    session_factory: sessionmaker[Session],
    settings: Settings,
    *,
    index_embeddings: bool = True,
) -> dict[str, Any]:
    """Idempotently seed Nexora Technologies Pvt. Ltd. demo organization, users, docs & data."""
    bundle = generate_nexora_datasets()
    persist_demo_json_datasets(bundle)

    result: dict[str, Any] = {
        "organization": DEMO_ORG_NAME,
        "slug": DEMO_ORG_SLUG,
        "users_created": 0,
        "documents_created": 0,
        "documents_indexed": 0,
        "tickets_created": 0,
        "anomalies_created": 0,
    }

    with session_factory() as db:
        # 1. Organization
        org = db.scalar(select(Organization).where(Organization.slug == DEMO_ORG_SLUG))
        if org is None:
            org = Organization(
                name=DEMO_ORG_NAME,
                slug=DEMO_ORG_SLUG,
                description=DEMO_ORG_METADATA["description"],
                is_active=True,
                settings=DEMO_ORG_METADATA,
            )
            db.add(org)
            db.flush()
        else:
            org.name = DEMO_ORG_NAME
            org.description = DEMO_ORG_METADATA["description"]
            org.settings = DEMO_ORG_METADATA
            db.flush()

        # 2. 7 Demo Users with real Argon2id hashes
        users_by_key: dict[str, User] = {}
        pw_hash = hash_password(settings.demo_user_password)
        for acct in DEMO_ACCOUNTS:
            existing = db.scalar(select(User).where(User.email == acct["email"]))
            if existing is None:
                existing = User(
                    organization_id=org.id,
                    email=acct["email"],
                    full_name=acct["full_name"],
                    hashed_password=pw_hash,
                    role=acct["role"],
                    is_active=True,
                    is_verified=True,
                )
                db.add(existing)
                db.flush()
                result["users_created"] += 1
            else:
                existing.organization_id = org.id
                existing.full_name = acct["full_name"]
                existing.role = acct["role"]
                existing.is_active = True
                existing.is_verified = True
                existing.hashed_password = pw_hash
            users_by_key[acct["key"]] = existing

        db.commit()
        admin_user = users_by_key["admin"]
        org_id: uuid.UUID = org.id

        # 3. Preloaded 19 Fictional Documents (deduped by checksum / filename)
        existing_filenames = set(
            db.scalars(select(Document.filename).where(Document.organization_id == org_id)).all()
        )
        doc_ids_to_index: list[uuid.UUID] = []
        generated_docs = generate_all_nexora_documents(bundle)
        for gen_doc in generated_docs:
            if gen_doc.filename in existing_filenames:
                continue
            doc = create_document_record(
                db,
                user=admin_user,
                filename=gen_doc.filename,
                content=gen_doc.content,
                title=gen_doc.title,
                allowed_roles=gen_doc.allowed_roles,
                settings=settings,
            )
            doc.metadata_json = {
                **(doc.metadata_json or {}),
                "department": gen_doc.department,
                "description": gen_doc.description,
                "is_demo": True,
                "demo_label": "DEMO DATA",
            }
            db.commit()
            doc_ids_to_index.append(doc.id)
            result["documents_created"] += 1

        # Also index any previously uploaded demo documents that haven't been indexed yet.
        unindexed_ids = list(
            db.scalars(
                select(Document.id).where(
                    Document.organization_id == org_id,
                    Document.status.in_(["uploaded", "failed"]),
                )
            ).all()
        )
        for uid in unindexed_ids:
            if uid not in doc_ids_to_index:
                doc_ids_to_index.append(uid)

        # 4. Populate 80 Support Tickets into `customer_tickets` (if empty)
        ticket_count = db.scalar(
            select(func.count(CustomerTicket.id)).where(CustomerTicket.organization_id == org_id)
        )
        if not ticket_count:
            for t in bundle.tickets:
                row = CustomerTicket(
                    organization_id=org_id,
                    submitted_by_id=users_by_key["sneha"].id,
                    subject=t["subject"],
                    body=t["body"],
                    channel=t["channel"],
                    ticket_type=t["ticket_type"],
                    predicted_sentiment=t["sentiment"],
                    sentiment_confidence=0.89 if t["sentiment"] == "negative" else 0.84,
                    predicted_category=t["issue_category"],
                    category_confidence=0.87,
                    predicted_priority=t["priority"],
                    priority_confidence=0.82,
                    predicted_intent=(
                        "billing_dispute"
                        if t["issue_category"] == "Payment Problems"
                        else "technical_support"
                        if t["issue_category"] == "Technical Issues"
                        else "general_inquiry"
                    ),
                    intent_confidence=0.88,
                    topic_label=t["issue_category"],
                    topic_keywords=[w.lower() for w in t["issue_category"].split()] + ["nexora"],
                    entities_json=[
                        {"type": "CUSTOMER_ID", "value": t["customer_id"]},
                        {"type": "TICKET_ID", "value": t["ticket_id"]},
                    ],
                    summary=f"{t['subject']}. Resolution SLA tracking: {t['resolution_time_hours']}h (DEMO DATA).",
                    nlp_model_version="nexora-demo-seed-v1",
                    confirmed_priority=t["priority"] if t["priority"] == "high" else None,
                    confirmed_at=datetime.now(timezone.utc) if t["priority"] == "high" else None,
                )
                db.add(row)
                result["tickets_created"] += 1
            db.commit()

        # 5. Populate Anomaly Alerts from genuine robust Z-score scan over telemetry
        alert_count = db.scalar(
            select(func.count(AnomalyAlert.id)).where(AnomalyAlert.organization_id == org_id)
        )
        if not alert_count:
            for anomaly in _detect_cpu_anomalies(bundle.server_logs):
                db.add(
                    AnomalyAlert(
                        organization_id=org_id,
                        status="open",
                        investigation_notes=[],
                        **anomaly,
                    )
                )
                result["anomalies_created"] += 1
            db.commit()

        # 6. Seed baseline Prediction, WorkflowExecution & Audit logs (if empty)
        pred_count = db.scalar(
            select(func.count(Prediction.id)).where(Prediction.organization_id == org_id)
        )
        if not pred_count:
            db.add(
                Prediction(
                    organization_id=org_id,
                    requested_by_id=users_by_key["arjun"].id,
                    task_type="sales_forecasting",
                    input_payload={"horizon_months": 3, "source": "nexora_demo_sales_2026"},
                    output_payload={
                        "top_product": bundle.summary["top_product"],
                        "fy2026_revenue_inr": bundle.summary["total_revenue_inr"],
                        "projected_q1_2027_inr": int(bundle.summary["total_revenue_inr"] * 0.285),
                        "demo_data": True,
                    },
                    confidence_score=0.86,
                    latency_ms=42,
                )
            )
            db.commit()

        wf_count = db.scalar(
            select(func.count(WorkflowExecution.id)).where(WorkflowExecution.organization_id == org_id)
        )
        if not wf_count:
            db.add(
                WorkflowExecution(
                    organization_id=org_id,
                    triggered_by_id=users_by_key["sneha"].id,
                    workflow_name="support_complaint_report",
                    workflow_type="langgraph_agent",
                    status="completed",
                    input_data={
                        "request": "Analyze all high-priority customer complaints and prepare a report for the support team."
                    },
                    output_data={
                        "intent": "analyze_complaints_and_report",
                        "approval_required": True,
                        "approval_status": "pending",
                        "proposed_action": {
                            "action_type": "send_email_digest",
                            "target": "support-leads@nexora-demo.example",
                            "payload_summary": "FY 2026 Payment Problems & SSO Escalation Summary (DEMO DATA)",
                        },
                        "report": {
                            "title": "High-Priority Customer Complaint Report — Nexora Demo",
                            "markdown": (
                                f"### Executive Summary (DEMO DATA)\n\n"
                                f"- Total analyzed tickets: **{bundle.summary['total_tickets']}**\n"
                                f"- Top complaint driver: **{bundle.summary['top_complaint_category']}** "
                                f"({bundle.summary['top_complaint_count']} tickets)\n"
                                f"- Primary issues: Duplicate billing charges, payment gateway timeouts, and SAML SSO login loops.\n\n"
                                f"### Recommended Actions\n"
                                f"1. Deploy idempotency checks on monthly billing retry workers.\n"
                                f"2. Add 2 temporary Tier-2 payment specialists during month-end renewals."
                            ),
                            "recommendations": [
                                "Add billing idempotency keys",
                                "Expand Tier-2 payment support during renewal peaks",
                            ],
                        },
                        "tool_activity": [
                            {
                                "tool_name": "fetch_customer_tickets",
                                "status": "success",
                                "duration_ms": 18,
                                "output_summary": f"Retrieved {bundle.summary['total_tickets']} authorized ticket records.",
                                "error": None,
                            },
                            {
                                "tool_name": "generate_report",
                                "status": "success",
                                "duration_ms": 24,
                                "output_summary": "Drafted markdown report awaiting human approval before email dispatch.",
                                "error": None,
                            },
                        ],
                        "final_message": "Report prepared and paused at human approval gate (DEMO DATA).",
                    },
                )
            )
            db.commit()

        audit_count = db.scalar(
            select(func.count(AuditLog.id)).where(AuditLog.organization_id == org_id)
        )
        if not audit_count:
            for actor_key, action, resource_type in [
                ("admin", "demo.workspace_seeded", "organization"),
                ("rahul", "analytics.sales_viewed", "dataset"),
                ("priya", "documents.hr_indexed", "document"),
                ("arjun", "ml.forecast_recorded", "prediction"),
                ("kiran", "anomaly.cpu_scan_completed", "anomaly_alert"),
            ]:
                db.add(
                    AuditLog(
                        organization_id=org_id,
                        actor_id=users_by_key[actor_key].id,
                        action=action,
                        resource_type=resource_type,
                        resource_id=str(org_id)[:8],
                        outcome="success",
                        details={"demo_data": True, "company": DEMO_ORG_NAME},
                    )
                )
            db.commit()

    # Run genuine RAG text extraction, chunking & embedding outside the open transaction
    if index_embeddings and doc_ids_to_index:
        for doc_id in doc_ids_to_index:
            process_document_indexing(
                session_factory=session_factory,
                document_id=doc_id,
                settings=settings,
            )
            result["documents_indexed"] += 1

    logger.info("Nexora demo workspace ready: %s", result)
    return result
