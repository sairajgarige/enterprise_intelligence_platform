"""Backend service orchestrating customer ticket NLP analysis, persistence, and analytics."""

from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.models.customer_ticket import CustomerTicket
from app.models.user import User
from app.services.audit_service import record_audit_event
from app.services.organization_service import enforce_org_isolation
from nlp_engine.pipelines.customer_analyzer import (
    analyze_ticket,
    detect_emerging_complaints,
    load_nlp_catalog,
    predict_category,
    predict_sentiment,
    summarize_text,
)


def get_nlp_models_metrics() -> dict[str, Any]:
    try:
        return load_nlp_catalog()
    except FileNotFoundError as exc:
        raise ServiceUnavailableError(str(exc)) from exc


def run_sentiment_only(text: str) -> dict[str, Any]:
    return predict_sentiment(text)


def run_category_only(text: str) -> dict[str, Any]:
    return predict_category(text)


def run_feedback_summary(texts: list[str], *, use_llm: bool = True) -> dict[str, Any]:
    joined = "\n".join(f"- {t.strip()}" for t in texts if t.strip())
    summary = summarize_text(joined, use_llm=use_llm)
    return {"item_count": len(texts), "summary": summary}


def analyze_and_optionally_persist_ticket(
    db: Session,
    *,
    user: User,
    subject: str,
    body: str,
    channel: str,
    ticket_type: str,
    persist: bool,
    use_llm_summary: bool,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict[str, Any]:
    analysis = analyze_ticket(
        subject=subject,
        body=body,
        ticket_type=ticket_type,
        use_llm_summary=use_llm_summary,
    )

    if not persist:
        return {
            "id": None,
            "subject": subject,
            "body": body,
            "channel": channel,
            "ticket_type": ticket_type,
            "predicted_sentiment": analysis["sentiment"],
            "sentiment_confidence": analysis["sentiment_confidence"],
            "predicted_category": analysis["category"],
            "category_confidence": analysis["category_confidence"],
            "predicted_priority": analysis["predicted_priority"],
            "priority_confidence": analysis["priority_confidence"],
            "predicted_intent": analysis["intent"],
            "intent_confidence": analysis["intent_confidence"],
            "topic_label": analysis["topic_label"],
            "topic_keywords": analysis["topic_keywords"],
            "entities_json": analysis["entities"],
            "summary": analysis["summary"],
            "nlp_model_version": analysis["nlp_model_version"],
            "confirmed_priority": None,
            "confirmed_at": None,
            "created_at": datetime.now(timezone.utc),
        }

    ticket = CustomerTicket(
        organization_id=user.organization_id,
        submitted_by_id=user.id,
        subject=subject.strip(),
        body=body.strip(),
        channel=channel,
        ticket_type=ticket_type,
        predicted_sentiment=analysis["sentiment"],
        sentiment_confidence=analysis["sentiment_confidence"],
        predicted_category=analysis["category"],
        category_confidence=analysis["category_confidence"],
        predicted_priority=analysis["predicted_priority"],
        priority_confidence=analysis["priority_confidence"],
        predicted_intent=analysis["intent"],
        intent_confidence=analysis["intent_confidence"],
        topic_label=analysis["topic_label"],
        topic_keywords=analysis["topic_keywords"],
        entities_json=analysis["entities"],
        summary=analysis["summary"],
        nlp_model_version=analysis["nlp_model_version"],
    )
    db.add(ticket)
    record_audit_event(
        db,
        action="nlp.ticket_analyzed",
        resource_type="customer_tickets",
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "sentiment": analysis["sentiment"],
            "category": analysis["category"],
            "predicted_priority": analysis["predicted_priority"],
        },
        commit=True,
    )
    return {
        "id": ticket.id,
        "subject": ticket.subject,
        "body": ticket.body,
        "channel": ticket.channel,
        "ticket_type": ticket.ticket_type,
        "predicted_sentiment": ticket.predicted_sentiment,
        "sentiment_confidence": ticket.sentiment_confidence,
        "predicted_category": ticket.predicted_category,
        "category_confidence": ticket.category_confidence,
        "predicted_priority": ticket.predicted_priority,
        "priority_confidence": ticket.priority_confidence,
        "predicted_intent": ticket.predicted_intent,
        "intent_confidence": ticket.intent_confidence,
        "topic_label": ticket.topic_label,
        "topic_keywords": ticket.topic_keywords,
        "entities_json": ticket.entities_json,
        "summary": ticket.summary,
        "nlp_model_version": ticket.nlp_model_version,
        "confirmed_priority": ticket.confirmed_priority,
        "confirmed_at": ticket.confirmed_at,
        "created_at": ticket.created_at,
    }


def list_org_tickets(
    db: Session,
    *,
    user: User,
    sentiment: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    limit: int = 100,
) -> list[CustomerTicket]:
    filters = [CustomerTicket.organization_id == user.organization_id]
    if sentiment:
        filters.append(CustomerTicket.predicted_sentiment == sentiment)
    if category:
        filters.append(CustomerTicket.predicted_category == category)
    if priority:
        filters.append(CustomerTicket.predicted_priority == priority)
    return list(
        db.scalars(
            select(CustomerTicket)
            .where(*filters)
            .order_by(CustomerTicket.created_at.desc())
            .limit(limit)
        ).all()
    )


def confirm_ticket_priority(
    db: Session,
    *,
    user: User,
    ticket_id: uuid.UUID,
    confirmed_priority: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CustomerTicket:
    ticket = db.get(CustomerTicket, ticket_id)
    if ticket is None:
        raise NotFoundError("Ticket not found.")
    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=ticket.organization_id,
        resource_type="customer_tickets",
        resource_id=str(ticket.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    ticket.confirmed_priority = confirmed_priority
    ticket.confirmed_by_id = user.id
    ticket.confirmed_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        action="nlp.ticket_priority_confirmed",
        resource_type="customer_tickets",
        resource_id=str(ticket.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "predicted_priority": ticket.predicted_priority,
            "confirmed_priority": confirmed_priority,
        },
        commit=True,
    )
    return ticket


def compute_customer_analytics(db: Session, *, user: User) -> dict[str, Any]:
    """Compute real tenant-scoped analytics from persisted CustomerTicket rows (zero fake data)."""
    tickets = list(
        db.scalars(
            select(CustomerTicket)
            .where(CustomerTicket.organization_id == user.organization_id)
            .order_by(CustomerTicket.created_at.asc())
        ).all()
    )
    if not tickets:
        return {
            "total_tickets": 0,
            "sentiment_distribution": {},
            "category_distribution": {},
            "predicted_priority_distribution": {},
            "confirmed_priority_distribution": {},
            "frequent_issues": [],
            "feedback_trends": [],
            "emerging_complaints": [],
        }

    sentiment_counts = Counter(t.predicted_sentiment or "unknown" for t in tickets)
    category_counts = Counter(t.predicted_category or "unknown" for t in tickets)
    pred_prio_counts = Counter(t.predicted_priority or "unknown" for t in tickets)
    conf_prio_counts = Counter(t.confirmed_priority for t in tickets if t.confirmed_priority)
    intent_counts = Counter(t.predicted_intent or "unknown" for t in tickets)

    daily_sentiment: dict[str, dict[str, int]] = defaultdict(lambda: {"positive": 0, "neutral": 0, "negative": 0})
    for t in tickets:
        day = t.created_at.strftime("%Y-%m-%d")
        s = t.predicted_sentiment or "neutral"
        if s in daily_sentiment[day]:
            daily_sentiment[day][s] += 1

    trends = [{"date": day, **vals} for day, vals in sorted(daily_sentiment.items())]

    midpoint = len(tickets) // 2
    baseline_cats = [t.predicted_category for t in tickets[:midpoint] if t.predicted_category]
    recent_cats = [t.predicted_category for t in tickets[midpoint:] if t.predicted_category]
    emerging = detect_emerging_complaints(recent_cats, baseline_cats) if midpoint >= 2 else []

    frequent = [
        {"issue": label, "count": cnt}
        for label, cnt in intent_counts.most_common(8)
    ]

    return {
        "total_tickets": len(tickets),
        "sentiment_distribution": dict(sentiment_counts),
        "category_distribution": dict(category_counts),
        "predicted_priority_distribution": dict(pred_prio_counts),
        "confirmed_priority_distribution": dict(conf_prio_counts),
        "frequent_issues": frequent,
        "feedback_trends": trends,
        "emerging_complaints": emerging,
    }
