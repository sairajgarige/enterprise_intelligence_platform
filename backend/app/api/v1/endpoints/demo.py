"""Demo Company (Nexora Technologies Pvt. Ltd.) login catalog & role-scoped analytics APIs.

Strictly enforces organization isolation and role-based access control on every
dataset endpoint so HR cannot read Sales/Finance, Employees cannot read restricted
departmental datasets, and demo data stays strictly separated from real tenants.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_db_session
from app.core.config import Settings
from app.core.exceptions import ForbiddenError
from app.core.permissions import Role
from app.models.anomaly import AnomalyAlert
from app.models.customer_ticket import CustomerTicket
from app.models.document import Document
from app.models.organization import Organization
from app.models.user import User
from app.services.demo_seed import load_demo_dataset
from app.services.document_service import is_user_authorized_for_doc
from data_engineering.demo.nexora_datasets import (
    DEMO_ACCOUNTS,
    DEMO_ORG_METADATA,
    DEMO_ORG_NAME,
    DEMO_ORG_SLUG,
)

router = APIRouter(prefix="/demo", tags=["Demo Company"])

_DATASET_ROLE_ALLOWLIST: dict[str, frozenset[str]] = {
    "employees": frozenset({Role.SUPER_ADMIN.value, Role.ORG_ADMIN.value, Role.HR_MANAGER.value}),
    "customers": frozenset(
        {
            Role.SUPER_ADMIN.value,
            Role.ORG_ADMIN.value,
            Role.BUSINESS_MANAGER.value,
            Role.DATA_ANALYST.value,
            Role.SUPPORT_MANAGER.value,
        }
    ),
    "sales": frozenset(
        {
            Role.SUPER_ADMIN.value,
            Role.ORG_ADMIN.value,
            Role.BUSINESS_MANAGER.value,
            Role.DATA_ANALYST.value,
        }
    ),
    "expenses": frozenset(
        {
            Role.SUPER_ADMIN.value,
            Role.ORG_ADMIN.value,
            Role.BUSINESS_MANAGER.value,
            Role.DATA_ANALYST.value,
        }
    ),
    "budgets": frozenset({Role.SUPER_ADMIN.value, Role.ORG_ADMIN.value, Role.BUSINESS_MANAGER.value}),
    "tickets": frozenset(
        {
            Role.SUPER_ADMIN.value,
            Role.ORG_ADMIN.value,
            Role.SUPPORT_MANAGER.value,
            Role.DATA_ANALYST.value,
            Role.BUSINESS_MANAGER.value,
        }
    ),
    "server_logs": frozenset(
        {
            Role.SUPER_ADMIN.value,
            Role.ORG_ADMIN.value,
            Role.IT_OPS_MANAGER.value,
            Role.DATA_ANALYST.value,
        }
    ),
    "incidents": frozenset(
        {Role.SUPER_ADMIN.value, Role.ORG_ADMIN.value, Role.IT_OPS_MANAGER.value}
    ),
}


def _require_demo_org(db: Session, user: User) -> Organization:
    org = db.get(Organization, user.organization_id)
    if org is None or org.slug != DEMO_ORG_SLUG:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo analytics are only available inside the Nexora Technologies demo organization.",
        )
    return org


@router.get("/accounts", summary="List fictional Nexora demo login accounts (non-production)")
def list_demo_accounts(settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    """Return preconfigured demo credentials strictly when demo mode is enabled outside prod."""
    if not settings.demo_mode_enabled or settings.environment == "production":
        return {"enabled": False, "organization": None, "accounts": []}
    return {
        "enabled": True,
        "demo_label": "DEMO DATA",
        "disclaimer": (
            "Nexora Technologies Pvt. Ltd. is a fictional demo company. All records, "
            "employees, financials, and documents are synthetic demonstration data."
        ),
        "organization": {
            "name": DEMO_ORG_NAME,
            "slug": DEMO_ORG_SLUG,
            **DEMO_ORG_METADATA,
        },
        "demo_password": settings.demo_user_password,
        "accounts": DEMO_ACCOUNTS,
    }


@router.get("/overview", summary="Role-scoped analytics overview computed from real Nexora demo datasets")
def get_demo_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    org = _require_demo_org(db, current_user)
    role = current_user.role

    # Count only documents the caller is authorized to read
    all_docs = db.scalars(select(Document).where(Document.organization_id == org.id)).all()
    authorized_docs = [d for d in all_docs if is_user_authorized_for_doc(current_user, d.allowed_roles)]

    payload: dict[str, Any] = {
        "is_demo": True,
        "demo_label": "DEMO DATA",
        "organization": {"name": org.name, "slug": org.slug, **DEMO_ORG_METADATA},
        "role": role,
        "authorized_document_count": len(authorized_docs),
        "total_org_document_count": len(all_docs) if role in (Role.ORG_ADMIN.value, Role.SUPER_ADMIN.value) else None,
        "authorized_documents": [
            {
                "id": str(d.id),
                "title": d.title,
                "filename": d.filename,
                "department": (d.metadata_json or {}).get("department", "General"),
                "status": d.status,
                "chunk_count": d.chunk_count,
            }
            for d in authorized_docs
        ],
        "hr": None,
        "sales": None,
        "finance": None,
        "support": None,
        "it_ops": None,
    }

    # HR analytics (Admin + HR Manager only)
    if role in _DATASET_ROLE_ALLOWLIST["employees"]:
        employees: list[dict[str, Any]] = load_demo_dataset("employees")
        by_dept: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for emp in employees:
            by_dept[emp["department"]].append(emp)
        payload["hr"] = {
            "total_employees": len(employees),
            "avg_attendance_pct": round(
                sum(e["attendance_pct"] for e in employees) / len(employees), 1
            ),
            "avg_performance_score": round(
                sum(e["performance_score"] for e in employees) / len(employees), 2
            ),
            "departments": [
                {
                    "department": dept,
                    "headcount": len(rows),
                    "avg_attendance_pct": round(
                        sum(r["attendance_pct"] for r in rows) / len(rows), 1
                    ),
                    "avg_performance_score": round(
                        sum(r["performance_score"] for r in rows) / len(rows), 2
                    ),
                }
                for dept, rows in by_dept.items()
            ],
            "employees": employees,
        }

    # Sales analytics (Admin + Business Manager + Data Analyst)
    if role in _DATASET_ROLE_ALLOWLIST["sales"]:
        sales: list[dict[str, Any]] = load_demo_dataset("sales")
        monthly_rev: dict[str, int] = defaultdict(int)
        product_rev: dict[str, int] = defaultdict(int)
        region_rev: dict[str, int] = defaultdict(int)
        total_units = 0
        for s in sales:
            monthly_rev[s["month"]] += s["sales_revenue_inr"]
            product_rev[s["product"]] += s["sales_revenue_inr"]
            region_rev[s["region"]] += s["sales_revenue_inr"]
            total_units += s["units_sold"]
        top_product = max(product_rev.items(), key=lambda kv: kv[1])
        payload["sales"] = {
            "total_revenue_inr": sum(monthly_rev.values()),
            "total_units_sold": total_units,
            "transaction_count": len(sales),
            "top_product": top_product[0],
            "top_product_revenue_inr": top_product[1],
            "monthly_trends": [
                {"month": m, "revenue_inr": rev} for m, rev in sorted(monthly_rev.items())
            ],
            "by_product": [
                {"product": p, "revenue_inr": rev}
                for p, rev in sorted(product_rev.items(), key=lambda kv: -kv[1])
            ],
            "by_region": [
                {"region": r, "revenue_inr": rev}
                for r, rev in sorted(region_rev.items(), key=lambda kv: -kv[1])
            ],
        }

    # Finance budget summary (Admin + Business Manager ONLY)
    if role in _DATASET_ROLE_ALLOWLIST["budgets"]:
        budgets: list[dict[str, Any]] = load_demo_dataset("budgets")
        payload["finance"] = {
            "total_allocated_inr": sum(b["allocated_budget_inr"] for b in budgets),
            "total_actual_inr": sum(b["actual_spend_inr"] for b in budgets),
            "departments": budgets,
        }

    # Support analytics (computed from live DB tickets + resolution times JSON)
    if role in _DATASET_ROLE_ALLOWLIST["tickets"]:
        raw_tickets: list[dict[str, Any]] = load_demo_dataset("tickets")
        db_tickets = db.scalars(
            select(CustomerTicket).where(CustomerTicket.organization_id == org.id)
        ).all()
        sent_counts: dict[str, int] = defaultdict(int)
        cat_counts: dict[str, int] = defaultdict(int)
        prio_counts: dict[str, int] = defaultdict(int)
        for t in db_tickets:
            if t.predicted_sentiment:
                sent_counts[t.predicted_sentiment] += 1
            if t.predicted_category:
                cat_counts[t.predicted_category] += 1
            if t.predicted_priority:
                prio_counts[t.predicted_priority] += 1
        avg_res = (
            round(sum(r["resolution_time_hours"] for r in raw_tickets) / len(raw_tickets), 1)
            if raw_tickets
            else 0.0
        )
        payload["support"] = {
            "total_tickets": len(db_tickets),
            "high_priority_count": prio_counts.get("high", 0),
            "avg_resolution_hours": avg_res,
            "sentiment_distribution": [
                {"name": k, "value": v} for k, v in sent_counts.items()
            ],
            "category_distribution": [
                {"name": k, "value": v}
                for k, v in sorted(cat_counts.items(), key=lambda kv: -kv[1])
            ],
            "priority_distribution": [
                {"name": k, "value": v} for k, v in prio_counts.items()
            ],
        }

    # IT Operations telemetry + live open anomaly alerts
    if role in _DATASET_ROLE_ALLOWLIST["server_logs"]:
        logs: list[dict[str, Any]] = load_demo_dataset("server_logs")
        by_srv: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in logs:
            by_srv[row["server_id"]].append(row)
        server_summary = [
            {
                "server_id": sid,
                "role": rows[0]["role"],
                "avg_cpu_pct": round(sum(r["cpu_usage_pct"] for r in rows) / len(rows), 1),
                "peak_cpu_pct": round(max(r["cpu_usage_pct"] for r in rows), 1),
                "avg_memory_pct": round(sum(r["memory_usage_pct"] for r in rows) / len(rows), 1),
                "avg_response_ms": round(sum(r["response_time_ms"] for r in rows) / len(rows), 1),
                "total_errors": sum(r["error_count"] for r in rows),
                "spike_count": sum(1 for r in rows if r["cpu_usage_pct"] >= 85.0),
            }
            for sid, rows in by_srv.items()
        ]
        open_alerts = db.scalars(
            select(AnomalyAlert)
            .where(AnomalyAlert.organization_id == org.id, AnomalyAlert.status == "open")
            .order_by(AnomalyAlert.anomaly_score.desc())
        ).all()
        incidents = (
            load_demo_dataset("incidents") if role in _DATASET_ROLE_ALLOWLIST["incidents"] else []
        )
        payload["it_ops"] = {
            "server_count": len(server_summary),
            "open_anomaly_count": len(open_alerts),
            "total_errors": sum(s["total_errors"] for s in server_summary),
            "servers": server_summary,
            "open_alerts": [
                {
                    "id": str(a.id),
                    "metric_name": a.metric_name,
                    "observed_value": a.observed_value,
                    "expected_baseline": a.expected_baseline,
                    "anomaly_score": a.anomaly_score,
                    "severity": a.severity,
                    "timestamp": a.event_timestamp.isoformat(),
                }
                for a in open_alerts
            ],
            "incidents": incidents,
        }

    return payload


@router.get("/datasets/{dataset_name}", summary="Fetch a raw Nexora demo dataset (strict RBAC enforced)")
def get_demo_dataset(
    dataset_name: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    _require_demo_org(db, current_user)
    if dataset_name not in _DATASET_ROLE_ALLOWLIST:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown dataset '{dataset_name}'.")
    allowed = _DATASET_ROLE_ALLOWLIST[dataset_name]
    if current_user.role not in allowed:
        raise ForbiddenError(
            f"Role '{current_user.role}' is not authorized to access dataset '{dataset_name}'."
        )
    rows = load_demo_dataset(dataset_name)
    return {
        "is_demo": True,
        "dataset": dataset_name,
        "row_count": len(rows),
        "rows": rows,
    }


@router.get("/stats", summary="Aggregate Nexora demo seed statistics (admin only)")
def get_demo_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    org = _require_demo_org(db, current_user)
    if current_user.role not in (Role.ORG_ADMIN.value, Role.SUPER_ADMIN.value):
        raise ForbiddenError("Only Company Admin may view full demo seed statistics.")
    return {
        "is_demo": True,
        "organization": org.name,
        "users": db.scalar(select(func.count(User.id)).where(User.organization_id == org.id)) or 0,
        "documents": db.scalar(select(func.count(Document.id)).where(Document.organization_id == org.id)) or 0,
        "tickets": db.scalar(select(func.count(CustomerTicket.id)).where(CustomerTicket.organization_id == org.id)) or 0,
        "anomaly_alerts": db.scalar(select(func.count(AnomalyAlert.id)).where(AnomalyAlert.organization_id == org.id)) or 0,
    }
