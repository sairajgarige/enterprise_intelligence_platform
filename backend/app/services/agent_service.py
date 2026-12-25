"""Agent workflow execution service binding LangGraph to tenant-isolated enterprise tools."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ai_engine.agents.orchestrator import build_enterprise_agent_graph
from ai_engine.agents.tools import (
    ENTERPRISE_TOOL_REGISTRY,
    execute_authorized_tool,
)
from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models.anomaly import AnomalyAlert
from app.models.customer_ticket import CustomerTicket
from app.models.document import Document
from app.models.user import User
from app.models.workflow_execution import WorkflowExecution
from app.services.audit_service import record_audit_event
from app.services.organization_service import enforce_org_isolation
from app.services.rag_service import search_documents


def list_registered_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": t.name,
            "description": t.description,
            "required_permission": t.required_permission.value,
            "requires_approval": t.requires_approval,
            "timeout_seconds": t.timeout_seconds,
        }
        for t in ENTERPRISE_TOOL_REGISTRY.values()
    ]


def _build_tenant_tool_handlers(
    db: Session,
    user: User,
    settings: Settings,
) -> dict[str, Any]:
    """Build closures strictly pinned to `user.organization_id` and `user.role`."""

    def handle_doc_search(args: BaseModel) -> dict[str, Any]:
        resp = search_documents(
            db=db,
            user=user,
            query=getattr(args, "query"),
            mode="hybrid",
            top_k=getattr(args, "top_k", 3),
            use_reranker=False,
            settings=settings,
        )
        items = [r.model_dump() for r in resp.results]
        return {"count": len(items), "items": items}

    def handle_ticket_retrieval(args: BaseModel) -> dict[str, Any]:
        filters = [CustomerTicket.organization_id == user.organization_id]
        prio = getattr(args, "priority", None)
        sent = getattr(args, "sentiment", None)
        cat = getattr(args, "category", None)
        if prio:
            # Matches either human-confirmed priority OR unconfirmed ML-predicted priority.
            filters.append(
                or_(
                    CustomerTicket.confirmed_priority == prio,
                    (CustomerTicket.confirmed_priority.is_(None) & (CustomerTicket.predicted_priority == prio)),
                )
            )
        if sent:
            filters.append(CustomerTicket.predicted_sentiment == sent)
        if cat:
            filters.append(CustomerTicket.predicted_category == cat)

        rows = db.scalars(
            select(CustomerTicket)
            .where(*filters)
            .order_by(CustomerTicket.created_at.desc())
            .limit(getattr(args, "limit", 50))
        ).all()
        items = [
            {
                "id": str(r.id),
                "subject": r.subject,
                "predicted_category": r.predicted_category,
                "predicted_sentiment": r.predicted_sentiment,
                "predicted_priority": r.predicted_priority,
                "confirmed_priority": r.confirmed_priority,
                "predicted_intent": r.predicted_intent,
                "summary": r.summary,
            }
            for r in rows
        ]
        return {"count": len(items), "items": items}

    def handle_anomaly_retrieval(args: BaseModel) -> dict[str, Any]:
        filters = [AnomalyAlert.organization_id == user.organization_id]
        sev = getattr(args, "severity", None)
        st = getattr(args, "status", None)
        if sev:
            filters.append(AnomalyAlert.severity == sev)
        if st:
            filters.append(AnomalyAlert.status == st)
        rows = db.scalars(
            select(AnomalyAlert)
            .where(*filters)
            .order_by(AnomalyAlert.event_timestamp.desc())
            .limit(getattr(args, "limit", 25))
        ).all()
        items = [
            {
                "id": str(r.id),
                "metric_name": r.metric_name,
                "severity": r.severity,
                "status": r.status,
                "anomaly_score": r.anomaly_score,
                "observed_value": r.observed_value,
            }
            for r in rows
        ]
        return {"count": len(items), "items": items}

    def handle_dashboard_snapshot(_: BaseModel) -> dict[str, Any]:
        doc_count = db.scalar(select(func.count(Document.id)).where(Document.organization_id == user.organization_id)) or 0
        ticket_count = db.scalar(select(func.count(CustomerTicket.id)).where(CustomerTicket.organization_id == user.organization_id)) or 0
        alert_count = db.scalar(select(func.count(AnomalyAlert.id)).where(AnomalyAlert.organization_id == user.organization_id)) or 0
        return {
            "count": 3,
            "documents": int(doc_count),
            "tickets": int(ticket_count),
            "anomaly_alerts": int(alert_count),
        }

    def handle_report_generation(args: BaseModel) -> dict[str, Any]:
        return {"status": "generated", "title": getattr(args, "title"), "count": 1}

    def handle_ml_lookup(args: BaseModel) -> dict[str, Any]:
        from ml_engine.inference.predictor import load_model_catalog

        catalog = load_model_catalog()
        key = getattr(args, "task_key")
        entry = catalog["models"].get(key)
        if entry is None:
            return {"count": 0, "error": f"Unknown model task '{key}'"}
        return {
            "count": 1,
            "task_key": key,
            "champion_model": entry["champion_model"],
            "selection_metric": entry["selection_metric"],
            "champion_score": entry["champion_score"],
        }

    return {
        "enterprise_document_search": handle_doc_search,
        "customer_ticket_retrieval": handle_ticket_retrieval,
        "anomaly_retrieval": handle_anomaly_retrieval,
        "dashboard_data_retrieval": handle_dashboard_snapshot,
        "report_generation": handle_report_generation,
        "ml_prediction_lookup": handle_ml_lookup,
    }


def run_agent_workflow(
    db: Session,
    *,
    user: User,
    user_request: str,
    max_steps: int,
    settings: Settings,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> WorkflowExecution:
    now = datetime.now(timezone.utc)
    wf = WorkflowExecution(
        organization_id=user.organization_id,
        triggered_by_id=user.id,
        workflow_name="enterprise_agent_orchestration",
        workflow_type="langgraph_agent",
        status="running",
        input_data={"request": user_request, "max_steps": max_steps},
        started_at=now,
    )
    db.add(wf)
    db.flush()

    handlers = _build_tenant_tool_handlers(db, user, settings)
    graph = build_enterprise_agent_graph(handlers)

    try:
        final_state = graph.invoke(
            {
                "organization_id": str(user.organization_id),
                "user_id": str(user.id),
                "user_role": user.role,
                "user_request": user_request,
                "max_steps": max_steps,
                "steps_taken": 0,
                "tool_activity": [],
                "security_flags": [],
            }
        )
    except Exception as exc:
        wf.status = "failed"
        wf.error_message = str(exc)[:1000]
        wf.completed_at = datetime.now(timezone.utc)
        record_audit_event(
            db,
            action="agent.workflow_failed",
            resource_type="workflow_executions",
            resource_id=str(wf.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            outcome="failure",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"error": str(exc)[:300]},
            commit=True,
        )
        return wf

    state_status = final_state.get("status", "completed")
    if state_status == "awaiting_approval":
        wf.status = "pending"
    elif state_status in ("blocked", "failed"):
        wf.status = "failed"
        wf.error_message = final_state.get("block_reason")
        wf.completed_at = datetime.now(timezone.utc)
    else:
        wf.status = "completed"
        wf.completed_at = datetime.now(timezone.utc)

    wf.output_data = {
        "intent": final_state.get("intent"),
        "workflow_state": state_status,
        "approval_required": bool(final_state.get("approval_required")),
        "approval_status": final_state.get("approval_status", "not_required"),
        "proposed_action": final_state.get("proposed_action"),
        "analysis": final_state.get("analysis"),
        "report": final_state.get("report"),
        "tool_activity": final_state.get("tool_activity", []),
        "security_flags": final_state.get("security_flags", []),
        "final_message": final_state.get("final_message", ""),
        "steps_taken": final_state.get("steps_taken", 0),
        "action_executed": False,
    }

    record_audit_event(
        db,
        action="agent.workflow_blocked" if state_status == "blocked" else "agent.workflow_executed",
        resource_type="workflow_executions",
        resource_id=str(wf.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        outcome="denied" if state_status == "blocked" else "success",
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "intent": final_state.get("intent"),
            "workflow_state": state_status,
            "tools_invoked": len(final_state.get("tool_activity", [])),
        },
        commit=True,
    )
    return wf


def decide_workflow_approval(
    db: Session,
    *,
    user: User,
    workflow_id: uuid.UUID,
    decision: str,
    comment: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> WorkflowExecution:
    wf = db.get(WorkflowExecution, workflow_id)
    if wf is None:
        raise NotFoundError("Workflow execution not found.")
    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=wf.organization_id,
        resource_type="workflow_executions",
        resource_id=str(wf.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )

    out = dict(wf.output_data or {})
    if not out.get("approval_required"):
        raise BadRequestError("This workflow does not require human approval.")

    # Idempotency / anti-replay guard: block repeated execution.
    if out.get("approval_status") != "pending" or out.get("action_executed"):
        raise ConflictError(
            f"Workflow approval was already processed (status: {out.get('approval_status')})."
        )

    now = datetime.now(timezone.utc)
    if decision == "reject":
        out["approval_status"] = "rejected"
        out["workflow_state"] = "rejected"
        out["approved_by"] = user.full_name
        out["approval_comment"] = comment
        out["final_message"] = "Proposed consequential action was rejected. No external action executed."
        wf.status = "cancelled"
        wf.completed_at = now
        wf.output_data = out
        record_audit_event(
            db,
            action="agent.approval_rejected",
            resource_type="workflow_executions",
            resource_id=str(wf.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"comment": comment},
            commit=True,
        )
        return wf

    # Execute ONLY the approved action via authorized tool gate.
    proposed = out.get("proposed_action") or {}
    tool_activity = list(out.get("tool_activity") or [])

    def _exec_handler(args: BaseModel) -> dict[str, Any]:
        return {
            "status": "dispatched_internal_record",
            "action_type": getattr(args, "action_type"),
            "target": getattr(args, "target"),
            "note": "Action logged in enterprise audit trail (configure SMTP/webhook for external dispatch).",
        }

    exec_res, rec = execute_authorized_tool(
        tool_name="execute_approved_action",
        raw_args=proposed,
        user_role=user.role,
        handler=_exec_handler,
        approval_granted=True,
        allowlist={"execute_approved_action"},
    )
    tool_activity.append(asdict(rec))
    out["tool_activity"] = tool_activity
    out["approved_by"] = user.full_name
    out["approval_comment"] = comment

    if rec.status == "success":
        out["approval_status"] = "approved"
        out["workflow_state"] = "completed"
        out["action_executed"] = True
        out["execution_result"] = exec_res
        out["final_message"] = f"Approved action '{proposed.get('action_type')}' executed once safely."
        wf.status = "completed"
    else:
        out["approval_status"] = "failed"
        out["workflow_state"] = "failed"
        out["final_message"] = rec.error or "Approved action failed."
        wf.status = "failed"
        wf.error_message = rec.error

    wf.completed_at = now
    wf.output_data = out

    record_audit_event(
        db,
        action="agent.approval_executed",
        resource_type="workflow_executions",
        resource_id=str(wf.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        outcome="success" if rec.status == "success" else "failure",
        ip_address=ip_address,
        user_agent=user_agent,
        details={"action_type": proposed.get("action_type"), "status": rec.status},
        commit=True,
    )
    return wf


def list_org_workflows(db: Session, user: User, limit: int = 50) -> list[WorkflowExecution]:
    return list(
        db.scalars(
            select(WorkflowExecution)
            .where(WorkflowExecution.organization_id == user.organization_id)
            .order_by(WorkflowExecution.created_at.desc())
            .limit(limit)
        ).all()
    )


def get_org_workflow(db: Session, user: User, workflow_id: uuid.UUID) -> WorkflowExecution:
    wf = db.get(WorkflowExecution, workflow_id)
    if wf is None:
        raise NotFoundError("Workflow execution not found.")
    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=wf.organization_id,
        resource_type="workflow_executions",
        resource_id=str(wf.id),
    )
    return wf
