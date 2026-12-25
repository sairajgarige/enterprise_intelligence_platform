"""AI agent workflow orchestration, tool registry, and human approval endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_client_meta, get_db_session, require_permissions
from app.core.config import Settings
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.agents import (
    AgentRunRequest,
    ApprovalDecisionRequest,
    ToolDescriptorResponse,
    WorkflowExecutionResponse,
)
from app.services.agent_service import (
    decide_workflow_approval,
    get_org_workflow,
    list_org_workflows,
    list_registered_tools,
    run_agent_workflow,
)

router = APIRouter(prefix="/agents", tags=["AI Agents & Workflows"])


@router.get(
    "/tools",
    response_model=list[ToolDescriptorResponse],
    summary="List registered enterprise tools and permission policies",
)
def get_tools(
    _: User = Depends(require_permissions(Permission.WORKFLOWS_READ)),
) -> list[ToolDescriptorResponse]:
    return [ToolDescriptorResponse(**t) for t in list_registered_tools()]


@router.post(
    "/run",
    response_model=WorkflowExecutionResponse,
    summary="Run the 5-node LangGraph enterprise agent workflow",
)
def run_workflow(
    payload: AgentRunRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.WORKFLOWS_EXECUTE)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> WorkflowExecutionResponse:
    ip_address, user_agent = get_client_meta(request)
    wf = run_agent_workflow(
        db,
        user=current_user,
        user_request=payload.request,
        max_steps=payload.max_steps,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return WorkflowExecutionResponse.model_validate(wf, from_attributes=True)


@router.get(
    "/workflows",
    response_model=list[WorkflowExecutionResponse],
    summary="List organization-scoped workflow execution history",
)
def get_workflows(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_permissions(Permission.WORKFLOWS_READ)),
    db: Session = Depends(get_db_session),
) -> list[WorkflowExecutionResponse]:
    rows = list_org_workflows(db, current_user, limit=limit)
    return [WorkflowExecutionResponse.model_validate(r, from_attributes=True) for r in rows]


@router.get(
    "/workflows/{workflow_id}",
    response_model=WorkflowExecutionResponse,
    summary="Inspect a single workflow execution and tool activity trace",
)
def get_workflow(
    workflow_id: uuid.UUID,
    current_user: User = Depends(require_permissions(Permission.WORKFLOWS_READ)),
    db: Session = Depends(get_db_session),
) -> WorkflowExecutionResponse:
    wf = get_org_workflow(db, current_user, workflow_id)
    return WorkflowExecutionResponse.model_validate(wf, from_attributes=True)


@router.post(
    "/workflows/{workflow_id}/approval",
    response_model=WorkflowExecutionResponse,
    summary="Approve or reject a pending consequential agent action (idempotent)",
)
def approve_or_reject_workflow(
    workflow_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.WORKFLOWS_EXECUTE)),
    db: Session = Depends(get_db_session),
) -> WorkflowExecutionResponse:
    ip_address, user_agent = get_client_meta(request)
    wf = decide_workflow_approval(
        db,
        user=current_user,
        workflow_id=workflow_id,
        decision=payload.decision,
        comment=payload.comment,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return WorkflowExecutionResponse.model_validate(wf, from_attributes=True)
