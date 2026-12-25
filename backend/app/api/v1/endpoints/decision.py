"""Root Cause Analysis, Decision Intelligence, and LP Staffing Optimization APIs."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_db_session, require_permissions
from app.core.config import Settings
from app.core.permissions import Permission
from app.models.anomaly import AnomalyAlert
from app.models.customer_ticket import CustomerTicket
from app.models.document import Document
from app.models.prediction import Prediction
from app.models.user import User
from app.models.workflow_execution import WorkflowExecution
from app.services.audit_service import record_audit_event
from app.services.rag_service import search_documents
from ml_engine.decision_intelligence.optimizer import optimize_support_staffing
from ml_engine.decision_intelligence.rca_engine import build_root_cause_report

router = APIRouter(prefix="/decision", tags=["Root Cause & Decision Intelligence"])


class RCARequest(BaseModel):
    problem_statement: str = Field(
        default="Investigate rising operational delays and high-priority payment complaints.",
        min_length=5,
        max_length=1000,
    )
    include_documents: bool = True


class StaffingOptimizeRequest(BaseModel):
    payment_share_pct: float = Field(default=18.0, ge=1.0, le=80.0)
    technical_share_pct: float = Field(default=47.0, ge=1.0, le=80.0)
    tickets_per_agent_per_day: float = Field(default=120.0, ge=5.0, le=1000.0)
    working_days_per_month: int = Field(default=22, ge=1, le=31)
    monthly_cost_per_agent_usd: float = Field(default=5500.0, ge=500.0, le=50000.0)
    budget_ceiling_usd: float = Field(default=950000.0, ge=10000.0, le=10000000.0)
    current_payment_staff: int = Field(default=12, ge=1, le=500)
    target_sla_utilization: float = Field(default=0.85, ge=0.4, le=1.0)
    forecast_horizon_days: int = Field(default=30, ge=7, le=60)


@router.get("/kpis", summary="Real tenant-scoped platform KPIs across all AI/ML modules")
def get_decision_kpis(
    current_user: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
    db: Session = Depends(get_db_session),
) -> dict[str, int]:
    org_id = current_user.organization_id
    return {
        "documents": int(db.scalar(select(func.count(Document.id)).where(Document.organization_id == org_id)) or 0),
        "tickets": int(db.scalar(select(func.count(CustomerTicket.id)).where(CustomerTicket.organization_id == org_id)) or 0),
        "high_priority_tickets": int(
            db.scalar(
                select(func.count(CustomerTicket.id)).where(
                    CustomerTicket.organization_id == org_id,
                    (CustomerTicket.confirmed_priority == "high")
                    | (
                        CustomerTicket.confirmed_priority.is_(None)
                        & (CustomerTicket.predicted_priority == "high")
                    ),
                )
            )
            or 0
        ),
        "open_anomalies": int(
            db.scalar(
                select(func.count(AnomalyAlert.id)).where(
                    AnomalyAlert.organization_id == org_id,
                    AnomalyAlert.status == "open",
                )
            )
            or 0
        ),
        "predictions": int(db.scalar(select(func.count(Prediction.id)).where(Prediction.organization_id == org_id)) or 0),
        "workflows": int(db.scalar(select(func.count(WorkflowExecution.id)).where(WorkflowExecution.organization_id == org_id)) or 0),
    }


@router.post("/rca", summary="Generate a statistical root-cause investigation report")
def run_rca(
    payload: RCARequest,
    current_user: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    org_id = current_user.organization_id
    tickets = [
        {
            "id": str(t.id),
            "predicted_priority": t.predicted_priority,
            "confirmed_priority": t.confirmed_priority,
            "predicted_sentiment": t.predicted_sentiment,
            "predicted_category": t.predicted_category,
        }
        for t in db.scalars(
            select(CustomerTicket).where(CustomerTicket.organization_id == org_id).limit(200)
        ).all()
    ]
    anomalies = [
        {"id": str(a.id), "severity": a.severity, "metric_name": a.metric_name}
        for a in db.scalars(
            select(AnomalyAlert).where(AnomalyAlert.organization_id == org_id).limit(100)
        ).all()
    ]

    docs: list[dict[str, Any]] = []
    if payload.include_documents:
        try:
            search_res = search_documents(
                db=db,
                user=current_user,
                query=payload.problem_statement,
                mode="hybrid",
                top_k=3,
                use_reranker=False,
                settings=settings,
            )
            docs = [r.model_dump() for r in search_res.results]
        except Exception:
            docs = []

    report = build_root_cause_report(
        problem_statement=payload.problem_statement,
        org_tickets=tickets,
        org_anomalies=anomalies,
        related_docs=docs,
    )
    record_audit_event(
        db,
        action="decision.rca_generated",
        resource_type="decision_intelligence",
        organization_id=org_id,
        actor_id=current_user.id,
        details={"tickets_reviewed": len(tickets), "anomalies_reviewed": len(anomalies)},
        commit=True,
    )
    return report


@router.post(
    "/staffing-optimize",
    summary="Run forecast-driven HiGHS Linear Programming staffing optimization",
)
def optimize_staffing(
    payload: StaffingOptimizeRequest,
    current_user: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    result = optimize_support_staffing(**payload.model_dump())
    record_audit_event(
        db,
        action="decision.staffing_optimized",
        resource_type="decision_intelligence",
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        details={
            "recommended_payment_staff": result["recommended_payment_staff"],
            "lp_feasible": result["lp_feasible"],
        },
        commit=True,
    )
    return result
