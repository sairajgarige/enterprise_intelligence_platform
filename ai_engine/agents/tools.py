"""Authorized enterprise tool registry with strict Pydantic schemas, RBAC, timeouts, and allowlists."""

from __future__ import annotations

import concurrent.futures
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.core.permissions import Permission, has_permission


class DocumentSearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)


class TicketRetrievalInput(BaseModel):
    priority: str | None = Field(default=None, pattern=r"^(low|medium|high)$")
    sentiment: str | None = Field(default=None, pattern=r"^(positive|neutral|negative)$")
    category: str | None = Field(default=None, max_length=80)
    limit: int = Field(default=50, ge=1, le=200)


class MLPredictionInput(BaseModel):
    task_key: str = Field(default="business_classification", max_length=100)
    horizon: int | None = Field(default=None, ge=1, le=60)


class AnomalyRetrievalInput(BaseModel):
    severity: str | None = Field(default=None, pattern=r"^(low|medium|high|critical)$")
    status: str | None = Field(default=None, max_length=32)
    limit: int = Field(default=25, ge=1, le=100)


class ReportGenerationInput(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    summary_scope: str = Field(default="support_team", max_length=100)
    include_recommendations: bool = True


class DashboardDataInput(BaseModel):
    include_modules: list[str] = Field(
        default_factory=lambda: ["tickets", "anomalies", "models", "documents"],
        max_length=10,
    )


class ApprovalActionInput(BaseModel):
    action_type: str = Field(
        pattern=r"^(send_email|modify_record|trigger_external_workflow|export_sensitive_report)$"
    )
    target: str = Field(min_length=2, max_length=200)
    payload_summary: str = Field(min_length=2, max_length=1000)


@dataclass(frozen=True)
class ToolDefinition:
    """Registered enterprise tool metadata and security policy."""

    name: str
    description: str
    input_schema: type[BaseModel]
    required_permission: Permission
    requires_approval: bool = False
    timeout_seconds: float = 10.0


@dataclass
class ToolExecutionRecord:
    """Audit trace emitted for every tool execution attempt."""

    tool_name: str
    status: str  # "success" | "denied" | "validation_error" | "timeout" | "error"
    duration_ms: float
    input_args: dict[str, Any] = field(default_factory=dict)
    output_summary: str = ""
    error: str | None = None


ENTERPRISE_TOOL_REGISTRY: dict[str, ToolDefinition] = {
    "enterprise_document_search": ToolDefinition(
        name="enterprise_document_search",
        description="Search authorized organization documents via hybrid RAG retrieval.",
        input_schema=DocumentSearchInput,
        required_permission=Permission.DOCUMENTS_READ,
        timeout_seconds=15.0,
    ),
    "customer_ticket_retrieval": ToolDefinition(
        name="customer_ticket_retrieval",
        description="Retrieve organization-scoped customer support tickets with optional filters.",
        input_schema=TicketRetrievalInput,
        required_permission=Permission.ANALYTICS_READ,
        timeout_seconds=10.0,
    ),
    "ml_prediction_lookup": ToolDefinition(
        name="ml_prediction_lookup",
        description="Query real trained ML models or forecasts from the model catalog.",
        input_schema=MLPredictionInput,
        required_permission=Permission.MODELS_READ,
        timeout_seconds=15.0,
    ),
    "anomaly_retrieval": ToolDefinition(
        name="anomaly_retrieval",
        description="Retrieve organization-scoped operational anomaly alerts.",
        input_schema=AnomalyRetrievalInput,
        required_permission=Permission.ANALYTICS_READ,
        timeout_seconds=10.0,
    ),
    "report_generation": ToolDefinition(
        name="report_generation",
        description="Generate a structured analytical report from authorized tool outputs.",
        input_schema=ReportGenerationInput,
        required_permission=Permission.ANALYTICS_READ,
        timeout_seconds=10.0,
    ),
    "dashboard_data_retrieval": ToolDefinition(
        name="dashboard_data_retrieval",
        description="Aggregate tenant-scoped KPI counts across documents, tickets, alerts, and models.",
        input_schema=DashboardDataInput,
        required_permission=Permission.ANALYTICS_READ,
        timeout_seconds=10.0,
    ),
    "execute_approved_action": ToolDefinition(
        name="execute_approved_action",
        description="Execute a consequential workflow action (requires prior human approval).",
        input_schema=ApprovalActionInput,
        required_permission=Permission.WORKFLOWS_EXECUTE,
        requires_approval=True,
        timeout_seconds=10.0,
    ),
}


def execute_authorized_tool(
    *,
    tool_name: str,
    raw_args: dict[str, Any],
    user_role: str,
    handler: Callable[[BaseModel], Any],
    approval_granted: bool = False,
    allowlist: set[str] | None = None,
) -> tuple[Any | None, ToolExecutionRecord]:
    """Validate allowlist, RBAC permission, approval gate, schema, and timeout before executing."""
    start = time.perf_counter()

    if allowlist is not None and tool_name not in allowlist:
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="denied",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=raw_args,
            error=f"Tool '{tool_name}' is not in the active workflow allowlist.",
        )

    tool_def = ENTERPRISE_TOOL_REGISTRY.get(tool_name)
    if tool_def is None:
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="denied",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=raw_args,
            error=f"Unknown or unregistered tool '{tool_name}'.",
        )

    if not has_permission(user_role, tool_def.required_permission):
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="denied",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=raw_args,
            error=(
                f"Role '{user_role}' lacks required permission "
                f"'{tool_def.required_permission.value}' for tool '{tool_name}'."
            ),
        )

    if tool_def.requires_approval and not approval_granted:
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="denied",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=raw_args,
            error=f"Tool '{tool_name}' requires explicit human approval before execution.",
        )

    try:
        validated = tool_def.input_schema.model_validate(raw_args)
    except ValidationError as exc:
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="validation_error",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=raw_args,
            error=f"Invalid tool arguments: {exc.errors()[0]['msg']}",
        )

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(handler, validated)
            result = future.result(timeout=tool_def.timeout_seconds)
        elapsed = round((time.perf_counter() - start) * 1000.0, 2)
        summary = f"Completed in {elapsed} ms"
        if isinstance(result, dict) and "count" in result:
            summary = f"Returned {result['count']} record(s) in {elapsed} ms"
        return result, ToolExecutionRecord(
            tool_name=tool_name,
            status="success",
            duration_ms=elapsed,
            input_args=validated.model_dump(),
            output_summary=summary,
        )
    except concurrent.futures.TimeoutError:
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="timeout",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=validated.model_dump(),
            error=f"Tool '{tool_name}' timed out after {tool_def.timeout_seconds}s.",
        )
    except Exception as exc:
        return None, ToolExecutionRecord(
            tool_name=tool_name,
            status="error",
            duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
            input_args=validated.model_dump(),
            error=str(exc)[:300],
        )
