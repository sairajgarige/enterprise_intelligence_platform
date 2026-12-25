"""Pydantic schemas for Customer Intelligence & NLP APIs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class TextInputRequest(BaseModel):
    text: str = Field(min_length=2, max_length=8000)


class TicketAnalyzeRequest(BaseModel):
    subject: str = Field(min_length=2, max_length=300)
    body: str = Field(min_length=5, max_length=10000)
    channel: Literal["email", "chat", "web", "phone", "api"] = "web"
    ticket_type: Literal["Incident", "Request", "Problem", "Change"] = "Incident"
    persist: bool = True
    use_llm_summary: bool = True


class TicketPriorityConfirmRequest(BaseModel):
    confirmed_priority: Literal["low", "medium", "high"]


class FeedbackSummarizeRequest(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=50)
    use_llm: bool = True


class CustomerTicketResponse(BaseModel):
    id: uuid.UUID | None = None
    subject: str
    body: str
    channel: str
    ticket_type: str
    predicted_sentiment: str | None = None
    sentiment_confidence: float | None = None
    predicted_category: str | None = None
    category_confidence: float | None = None
    predicted_priority: str | None = None
    priority_confidence: float | None = None
    predicted_intent: str | None = None
    intent_confidence: float | None = None
    topic_label: str | None = None
    topic_keywords: list[str] = Field(default_factory=list)
    entities_json: list[dict[str, Any]] = Field(default_factory=list)
    summary: str | None = None
    nlp_model_version: str | None = None
    confirmed_priority: str | None = None
    confirmed_at: datetime | None = None
    created_at: datetime | None = None


class CustomerAnalyticsResponse(BaseModel):
    total_tickets: int
    sentiment_distribution: dict[str, int]
    category_distribution: dict[str, int]
    predicted_priority_distribution: dict[str, int]
    confirmed_priority_distribution: dict[str, int]
    frequent_issues: list[dict[str, Any]]
    feedback_trends: list[dict[str, Any]]
    emerging_complaints: list[dict[str, Any]]
