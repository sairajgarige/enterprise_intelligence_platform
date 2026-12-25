"""Stateful 5-node LangGraph agent orchestration with RBAC, safety guards, and human approval.

Agents (nodes):
1. Request Understanding Agent
2. Knowledge Retrieval Agent
3. Data Analysis Agent
4. Reporting Agent
5. Workflow Execution Agent (enforces human-in-the-loop approval before consequential actions)
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from ai_engine.agents.tools import execute_authorized_tool
from ai_engine.rag.security import scan_for_prompt_injection


class AgentWorkflowState(TypedDict, total=False):
    """Tenant-isolated workflow state passed across LangGraph nodes."""

    # Context (never leaked across organizations)
    organization_id: str
    user_id: str
    user_role: str
    user_request: str
    max_steps: int
    steps_taken: int

    # Request understanding outputs
    intent: str
    selected_tools: list[str]
    priority_filter: str | None
    sentiment_filter: str | None
    proposed_action: dict[str, Any] | None
    blocked: bool
    block_reason: str | None
    security_flags: list[str]

    # Retrieved authorized records
    retrieved_tickets: list[dict[str, Any]]
    retrieved_documents: list[dict[str, Any]]
    retrieved_anomalies: list[dict[str, Any]]
    dashboard_snapshot: dict[str, Any]

    # Analysis & reporting
    analysis: dict[str, Any]
    report: dict[str, Any]

    # Tool activity audit & execution status
    tool_activity: list[dict[str, Any]]
    approval_required: bool
    approval_status: str  # "not_required" | "pending" | "approved" | "rejected"
    status: str  # "completed" | "awaiting_approval" | "blocked" | "failed"
    final_message: str


READ_ALLOWLIST = {
    "enterprise_document_search",
    "customer_ticket_retrieval",
    "ml_prediction_lookup",
    "anomaly_retrieval",
    "report_generation",
    "dashboard_data_retrieval",
}

_HIGH_PRIO_RE = re.compile(r"\bhigh[- ]priority|critical|urgent\b", re.IGNORECASE)
_NEGATIVE_RE = re.compile(r"\bnegative|unhappy|angry|complaint\b", re.IGNORECASE)
_EMAIL_ACTION_RE = re.compile(r"\b(send|email|notify|share|dispatch|export|deliver)\b", re.IGNORECASE)
_ANOMALY_RE = re.compile(r"\b(anomal|alert|spike|outage|cpu)\b", re.IGNORECASE)
_DOC_RE = re.compile(r"\b(document|policy|runbook|knowledge|sla|guide)\b", re.IGNORECASE)
_REPORT_RE = re.compile(r"\b(report|summary|brief|digest|support team)\b", re.IGNORECASE)


def build_enterprise_agent_graph(
    tool_handlers: dict[str, Callable[[BaseModel], Any]],
) -> Any:
    """Compile the modular 5-node LangGraph StateGraph bound to caller-scoped tool handlers."""

    def request_understanding_node(state: AgentWorkflowState) -> dict[str, Any]:
        steps = state.get("steps_taken", 0) + 1
        max_steps = state.get("max_steps", 8)
        query = state.get("user_request", "")
        flags: list[str] = list(state.get("security_flags") or [])

        if steps > max_steps:
            return {
                "steps_taken": steps,
                "blocked": True,
                "status": "failed",
                "block_reason": "Workflow execution step limit exceeded.",
                "final_message": "Workflow stopped after reaching the configured execution step limit.",
            }

        scan = scan_for_prompt_injection(query, neutralize=False)
        if scan.flagged:
            flags.extend(f"prompt_injection:{r}" for r in scan.matched_rules)
            return {
                "steps_taken": steps,
                "blocked": True,
                "status": "blocked",
                "security_flags": flags,
                "block_reason": "Prompt-injection pattern detected in agent request.",
                "final_message": (
                    "Request blocked by agent safety guardrails due to potential prompt-injection "
                    "or instruction-override patterns."
                ),
            }

        tools: list[str] = ["customer_ticket_retrieval", "dashboard_data_retrieval"]
        if _DOC_RE.search(query):
            tools.append("enterprise_document_search")
        if _ANOMALY_RE.search(query):
            tools.append("anomaly_retrieval")
        if _REPORT_RE.search(query):
            tools.append("report_generation")

        priority_filter = "high" if _HIGH_PRIO_RE.search(query) else None
        sentiment_filter = "negative" if _NEGATIVE_RE.search(query) else None

        proposed_action: dict[str, Any] | None = None
        if _EMAIL_ACTION_RE.search(query) or _REPORT_RE.search(query):
            action_type = "send_email" if re.search(r"\b(send|email|notify)\b", query, re.IGNORECASE) else "export_sensitive_report"
            proposed_action = {
                "action_type": action_type,
                "target": "support-team@organization",
                "payload_summary": f"Deliver generated report for request: {query[:140]}",
            }

        intent = (
            "analyze_complaints_and_report"
            if ("complaint" in query.lower() or "ticket" in query.lower() or _REPORT_RE.search(query))
            else "enterprise_analysis"
        )

        return {
            "steps_taken": steps,
            "blocked": False,
            "intent": intent,
            "selected_tools": tools,
            "priority_filter": priority_filter,
            "sentiment_filter": sentiment_filter,
            "proposed_action": proposed_action,
            "security_flags": flags,
        }

    def knowledge_retrieval_node(state: AgentWorkflowState) -> dict[str, Any]:
        steps = state.get("steps_taken", 0) + 1
        role = state["user_role"]
        selected = state.get("selected_tools", [])
        activity = list(state.get("tool_activity") or [])

        tickets: list[dict[str, Any]] = []
        docs: list[dict[str, Any]] = []
        anomalies: list[dict[str, Any]] = []
        snapshot: dict[str, Any] = {}

        if "customer_ticket_retrieval" in selected and "customer_ticket_retrieval" in tool_handlers:
            args: dict[str, Any] = {"limit": 100}
            if state.get("priority_filter"):
                args["priority"] = state["priority_filter"]
            res, rec = execute_authorized_tool(
                tool_name="customer_ticket_retrieval",
                raw_args=args,
                user_role=role,
                handler=tool_handlers["customer_ticket_retrieval"],
                allowlist=READ_ALLOWLIST,
            )
            activity.append(asdict(rec))
            if res and "items" in res:
                tickets = res["items"]

        if "enterprise_document_search" in selected and "enterprise_document_search" in tool_handlers:
            res, rec = execute_authorized_tool(
                tool_name="enterprise_document_search",
                raw_args={"query": state["user_request"][:200], "top_k": 3},
                user_role=role,
                handler=tool_handlers["enterprise_document_search"],
                allowlist=READ_ALLOWLIST,
            )
            activity.append(asdict(rec))
            if res and "items" in res:
                docs = res["items"]

        if "anomaly_retrieval" in selected and "anomaly_retrieval" in tool_handlers:
            res, rec = execute_authorized_tool(
                tool_name="anomaly_retrieval",
                raw_args={"limit": 20},
                user_role=role,
                handler=tool_handlers["anomaly_retrieval"],
                allowlist=READ_ALLOWLIST,
            )
            activity.append(asdict(rec))
            if res and "items" in res:
                anomalies = res["items"]

        if "dashboard_data_retrieval" in selected and "dashboard_data_retrieval" in tool_handlers:
            res, rec = execute_authorized_tool(
                tool_name="dashboard_data_retrieval",
                raw_args={"include_modules": ["tickets", "anomalies", "documents"]},
                user_role=role,
                handler=tool_handlers["dashboard_data_retrieval"],
                allowlist=READ_ALLOWLIST,
            )
            activity.append(asdict(rec))
            if res:
                snapshot = res

        return {
            "steps_taken": steps,
            "retrieved_tickets": tickets,
            "retrieved_documents": docs,
            "retrieved_anomalies": anomalies,
            "dashboard_snapshot": snapshot,
            "tool_activity": activity,
        }

    def data_analysis_node(state: AgentWorkflowState) -> dict[str, Any]:
        steps = state.get("steps_taken", 0) + 1
        tickets = state.get("retrieved_tickets") or []
        anomalies = state.get("retrieved_anomalies") or []

        cat_counts = Counter(t.get("predicted_category") or "Uncategorized" for t in tickets)
        sent_counts = Counter(t.get("predicted_sentiment") or "unknown" for t in tickets)
        intent_counts = Counter(t.get("predicted_intent") or "unknown" for t in tickets)
        prio_counts = Counter(
            t.get("confirmed_priority") or t.get("predicted_priority") or "unknown"
            for t in tickets
        )

        recurring = [
            {"issue": name, "count": cnt}
            for name, cnt in intent_counts.most_common(5)
        ]

        analysis = {
            "analyzed_ticket_count": len(tickets),
            "priority_filter_applied": state.get("priority_filter"),
            "category_breakdown": dict(cat_counts),
            "sentiment_breakdown": dict(sent_counts),
            "priority_breakdown": dict(prio_counts),
            "recurring_issues": recurring,
            "open_anomaly_count": len(anomalies),
            "document_references_count": len(state.get("retrieved_documents") or []),
        }
        return {"steps_taken": steps, "analysis": analysis}

    def reporting_node(state: AgentWorkflowState) -> dict[str, Any]:
        steps = state.get("steps_taken", 0) + 1
        analysis = state.get("analysis") or {}
        tickets = state.get("retrieved_tickets") or []
        role = state["user_role"]
        activity = list(state.get("tool_activity") or [])

        title = (
            "High-Priority Customer Complaint Report"
            if state.get("priority_filter") == "high"
            else "Enterprise Intelligence Analysis Report"
        )
        res, rec = execute_authorized_tool(
            tool_name="report_generation",
            raw_args={
                "title": title,
                "summary_scope": "support_team",
                "include_recommendations": True,
            },
            user_role=role,
            handler=tool_handlers.get("report_generation", lambda _: {"status": "generated"}),
            allowlist=READ_ALLOWLIST,
        )
        activity.append(asdict(rec))

        cat_lines = (
            "\n".join(f"- **{k}**: {v} ticket(s)" for k, v in analysis.get("category_breakdown", {}).items())
            or "- No matching tickets found in this organization."
        )
        issue_lines = (
            "\n".join(f"- `{item['issue']}` ({item['count']} occurrence(s))" for item in analysis.get("recurring_issues", []))
            or "- No recurring issues identified yet."
        )
        sample_subjects = [t.get("subject", "Untitled") for t in tickets[:5]]
        recommendations = [
            "Prioritize triage review for the highest-volume complaint category above.",
            "Confirm ML-predicted priorities with a Support Manager before escalating SLAs.",
        ]
        if analysis.get("open_anomaly_count", 0) > 0:
            recommendations.append(
                f"Correlate complaint spikes with {analysis['open_anomaly_count']} open operational anomaly alert(s)."
            )

        markdown = (
            f"# {title}\n\n"
            f"**Tickets Analyzed:** {analysis.get('analyzed_ticket_count', 0)}"
            f"{' (filtered: high priority)' if state.get('priority_filter') == 'high' else ''}\n\n"
            f"## Complaint Category Breakdown\n{cat_lines}\n\n"
            f"## Recurring Issues\n{issue_lines}\n\n"
            f"## Recommended Actions\n"
            + "\n".join(f"- {r}" for r in recommendations)
        )

        report = {
            "title": title,
            "markdown": markdown,
            "sample_ticket_subjects": sample_subjects,
            "recommendations": recommendations,
            "metrics": analysis,
            "generated_ok": bool(res),
        }
        return {"steps_taken": steps, "report": report, "tool_activity": activity}

    def workflow_execution_node(state: AgentWorkflowState) -> dict[str, Any]:
        steps = state.get("steps_taken", 0) + 1
        proposed = state.get("proposed_action")
        if proposed:
            return {
                "steps_taken": steps,
                "approval_required": True,
                "approval_status": "pending",
                "status": "awaiting_approval",
                "final_message": (
                    "Analysis and report complete. Consequential action "
                    f"('{proposed['action_type']}') is paused awaiting explicit human approval."
                ),
            }
        return {
            "steps_taken": steps,
            "approval_required": False,
            "approval_status": "not_required",
            "status": "completed",
            "final_message": "Workflow completed safely with read-only authorized tools.",
        }

    def _route_after_understanding(state: AgentWorkflowState) -> str:
        return "done" if state.get("blocked") else "retrieve"

    graph = StateGraph(AgentWorkflowState)
    graph.add_node("request_understanding", request_understanding_node)
    graph.add_node("knowledge_retrieval", knowledge_retrieval_node)
    graph.add_node("data_analysis", data_analysis_node)
    graph.add_node("reporting", reporting_node)
    graph.add_node("workflow_execution", workflow_execution_node)

    graph.add_edge(START, "request_understanding")
    graph.add_conditional_edges(
        "request_understanding",
        _route_after_understanding,
        {"done": END, "retrieve": "knowledge_retrieval"},
    )
    graph.add_edge("knowledge_retrieval", "data_analysis")
    graph.add_edge("data_analysis", "reporting")
    graph.add_edge("reporting", "workflow_execution")
    graph.add_edge("workflow_execution", END)

    return graph.compile()
