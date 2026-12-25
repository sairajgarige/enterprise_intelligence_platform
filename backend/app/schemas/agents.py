"""Pydantic schemas for AI agent workflows, tool execution, and human approval gates."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentRunRequest(BaseModel):
    request: str = Field(min_length=3, max_length=2000)
    max_steps: int = Field(default=8, ge=1, le=20)


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    comment: str | None = Field(default=None, max_length=1000)


class WorkflowExecutionResponse(BaseModel):
    id: uuid.UUID
    workflow_name: str
    workflow_type: str
    status: str
    input_data: dict[str, Any]
    output_data: dict[str, Any] | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class ToolDescriptorResponse(BaseModel):
    name: str
    description: str
    required_permission: str
    requires_approval: bool
    timeout_seconds: float
