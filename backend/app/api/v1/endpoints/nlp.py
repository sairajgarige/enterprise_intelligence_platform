"""Customer Intelligence & NLP endpoints."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_meta, get_db_session, require_permissions
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.nlp import (
    CustomerAnalyticsResponse,
    CustomerTicketResponse,
    FeedbackSummarizeRequest,
    TextInputRequest,
    TicketAnalyzeRequest,
    TicketPriorityConfirmRequest,
)
from app.services.nlp_service import (
    analyze_and_optionally_persist_ticket,
    compute_customer_analytics,
    confirm_ticket_priority,
    get_nlp_models_metrics,
    list_org_tickets,
    run_category_only,
    run_feedback_summary,
    run_sentiment_only,
)

router = APIRouter(prefix="/nlp", tags=["Customer Intelligence & NLP"])


@router.get("/models", summary="NLP model comparison metrics, macro F1, and confusion matrices")
def get_nlp_metrics(
    _: User = Depends(require_permissions(Permission.MODELS_READ)),
) -> dict[str, Any]:
    return get_nlp_models_metrics()


@router.post("/sentiment", summary="Predict customer feedback sentiment")
def predict_feedback_sentiment(
    payload: TextInputRequest,
    _: User = Depends(require_permissions(Permission.CONVERSATIONS_READ)),
) -> dict[str, Any]:
    return run_sentiment_only(payload.text)


@router.post("/classify", summary="Classify a support ticket into an enterprise category")
def classify_ticket(
    payload: TextInputRequest,
    _: User = Depends(require_permissions(Permission.CONVERSATIONS_READ)),
) -> dict[str, Any]:
    return run_category_only(payload.text)


@router.post("/summarize", summary="Summarize customer feedback entries using local FLAN-T5")
def summarize_feedback(
    payload: FeedbackSummarizeRequest,
    _: User = Depends(require_permissions(Permission.CONVERSATIONS_READ)),
) -> dict[str, Any]:
    return run_feedback_summary(payload.texts, use_llm=payload.use_llm)


@router.post(
    "/tickets/analyze",
    response_model=CustomerTicketResponse,
    summary="Run full NLP analysis on a customer ticket and optionally persist it",
)
def analyze_customer_ticket(
    payload: TicketAnalyzeRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CONVERSATIONS_WRITE)),
    db: Session = Depends(get_db_session),
) -> CustomerTicketResponse:
    ip_address, user_agent = get_client_meta(request)
    res = analyze_and_optionally_persist_ticket(
        db,
        user=current_user,
        subject=payload.subject,
        body=payload.body,
        channel=payload.channel,
        ticket_type=payload.ticket_type,
        persist=payload.persist,
        use_llm_summary=payload.use_llm_summary,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return CustomerTicketResponse(**res)


@router.get(
    "/tickets",
    response_model=list[CustomerTicketResponse],
    summary="List organization-scoped customer tickets with optional NLP filters",
)
def list_tickets(
    sentiment: str | None = Query(default=None),
    category: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
    db: Session = Depends(get_db_session),
) -> list[CustomerTicketResponse]:
    rows = list_org_tickets(
        db,
        user=current_user,
        sentiment=sentiment,
        category=category,
        priority=priority,
        limit=limit,
    )
    return [CustomerTicketResponse.model_validate(r, from_attributes=True) for r in rows]


@router.patch(
    "/tickets/{ticket_id}/confirm-priority",
    response_model=CustomerTicketResponse,
    summary="Confirm business priority without overwriting model-predicted priority",
)
def confirm_priority(
    ticket_id: uuid.UUID,
    payload: TicketPriorityConfirmRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CONVERSATIONS_WRITE)),
    db: Session = Depends(get_db_session),
) -> CustomerTicketResponse:
    ip_address, user_agent = get_client_meta(request)
    ticket = confirm_ticket_priority(
        db,
        user=current_user,
        ticket_id=ticket_id,
        confirmed_priority=payload.confirmed_priority,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return CustomerTicketResponse.model_validate(ticket, from_attributes=True)


@router.get(
    "/analytics",
    response_model=CustomerAnalyticsResponse,
    summary="Compute tenant-scoped customer intelligence distributions and trends",
)
def get_customer_analytics(
    current_user: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
    db: Session = Depends(get_db_session),
) -> CustomerAnalyticsResponse:
    data = compute_customer_analytics(db, user=current_user)
    return CustomerAnalyticsResponse(**data)
