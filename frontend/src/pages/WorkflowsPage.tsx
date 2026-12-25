import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, GitBranch, Play, RefreshCw, ShieldCheck, XCircle } from "lucide-react";
import { apiClient } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

interface ToolActivity {
  tool_name: string;
  status: string;
  duration_ms: number;
  output_summary: string;
  error: string | null;
}

interface WorkflowOutput {
  intent?: string;
  workflow_state?: string;
  approval_required?: boolean;
  approval_status?: string;
  proposed_action?: {
    action_type: string;
    target: string;
    payload_summary: string;
  } | null;
  report?: {
    title: string;
    markdown: string;
    recommendations: string[];
  } | null;
  tool_activity?: ToolActivity[];
  security_flags?: string[];
  final_message?: string;
  action_executed?: boolean;
}

interface WorkflowItem {
  id: string;
  workflow_name: string;
  status: string;
  input_data: { request?: string };
  output_data: WorkflowOutput | null;
  error_message: string | null;
  created_at: string;
}

interface ToolInfo {
  name: string;
  description: string;
  required_permission: string;
  requires_approval: boolean;
  timeout_seconds: number;
}

const DEFAULT_PROMPT =
  "Analyze all high-priority customer complaints and prepare a report for the support team.";

export const WorkflowsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canExecute = hasPermission("workflows:execute");

  const [requestText, setRequestText] = useState(DEFAULT_PROMPT);
  const [workflows, setWorkflows] = useState<WorkflowItem[]>([]);
  const [tools, setTools] = useState<ToolInfo[]>([]);
  const [selected, setSelected] = useState<WorkflowItem | null>(null);
  const [approvalComment, setApprovalComment] = useState("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [wfRes, toolRes] = await Promise.all([
        apiClient.get<WorkflowItem[]>("/agents/workflows"),
        apiClient.get<ToolInfo[]>("/agents/tools"),
      ]);
      setWorkflows(wfRes.data);
      setTools(toolRes.data);
      if (wfRes.data.length > 0 && !selected) {
        setSelected(wfRes.data[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load workflows.");
    }
  }, [selected]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!requestText.trim()) return;
    setError(null);
    setRunning(true);
    try {
      const { data } = await apiClient.post<WorkflowItem>("/agents/run", {
        request: requestText.trim(),
        max_steps: 8,
      });
      setSelected(data);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Workflow execution failed.");
    } finally {
      setRunning(false);
    }
  };

  const handleDecision = async (wfId: string, decision: "approve" | "reject") => {
    setError(null);
    try {
      const { data } = await apiClient.post<WorkflowItem>(`/agents/workflows/${wfId}/approval`, {
        decision,
        comment: approvalComment || undefined,
      });
      setSelected(data);
      setApprovalComment("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval action failed.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Autonomous Agent Workflows (LangGraph)
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Stateful 5-node orchestration with tool allowlists, backend RBAC checks, and
            human-in-the-loop approval gates.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadData()}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {canExecute && (
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-indigo-600" />
            <h3 className="text-sm font-semibold text-slate-900">Launch Agent Workflow</h3>
          </div>
          <form onSubmit={handleRun} className="mt-3 flex flex-wrap gap-3">
            <input
              type="text"
              value={requestText}
              onChange={(e) => setRequestText(e.target.value)}
              className="min-w-[260px] flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
            <button
              type="submit"
              disabled={running}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              {running ? "Running graph…" : "Run Workflow"}
            </button>
          </form>
        </section>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:col-span-1">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Execution History ({workflows.length})
          </h3>
          <div className="mt-3 space-y-2">
            {workflows.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-400">No workflow runs yet.</p>
            ) : (
              workflows.map((wf) => (
                <button
                  key={wf.id}
                  type="button"
                  onClick={() => setSelected(wf)}
                  className={`w-full rounded-lg border p-3 text-left transition ${
                    selected?.id === wf.id
                      ? "border-indigo-500 bg-indigo-50/40"
                      : "border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge status={wf.output_data?.approval_status === "pending" ? "pending" : wf.status} />
                    <span className="font-mono text-[10px] text-slate-500">
                      {new Date(wf.created_at).toLocaleTimeString()}
                    </span>
                  </div>
                  <p className="mt-1.5 line-clamp-2 text-xs font-medium text-slate-800">
                    {wf.input_data.request}
                  </p>
                </button>
              ))
            )}
          </div>
        </section>

        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          {!selected ? (
            <p className="py-12 text-center text-xs text-slate-500">
              Select a workflow execution to inspect its report, approval gate, and tool activity.
            </p>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">
                    {selected.output_data?.report?.title ?? "Workflow Execution Details"}
                  </h3>
                  <p className="text-xs text-slate-500">{selected.output_data?.final_message}</p>
                </div>
                <StatusBadge
                  status={
                    selected.output_data?.approval_status === "pending"
                      ? "pending"
                      : selected.status
                  }
                />
              </div>

              {selected.output_data?.approval_status === "pending" && canExecute && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs">
                  <div className="flex items-center gap-2 font-semibold text-amber-900">
                    <ShieldCheck className="h-4 w-4 text-amber-600" />
                    Human Approval Required
                  </div>
                  <p className="mt-1 text-amber-800">
                    Proposed action:{" "}
                    <code>{selected.output_data.proposed_action?.action_type}</code> →{" "}
                    <strong>{selected.output_data.proposed_action?.target}</strong>
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <input
                      type="text"
                      value={approvalComment}
                      onChange={(e) => setApprovalComment(e.target.value)}
                      placeholder="Optional approval comment…"
                      className="flex-1 rounded border border-amber-300 bg-white px-2.5 py-1.5"
                    />
                    <button
                      type="button"
                      onClick={() => void handleDecision(selected.id, "approve")}
                      className="inline-flex items-center gap-1 rounded bg-emerald-600 px-3 py-1.5 font-medium text-white hover:bg-emerald-700"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Approve &amp; Execute
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDecision(selected.id, "reject")}
                      className="inline-flex items-center gap-1 rounded bg-rose-600 px-3 py-1.5 font-medium text-white hover:bg-rose-700"
                    >
                      <XCircle className="h-3.5 w-3.5" /> Reject
                    </button>
                  </div>
                </div>
              )}

              {selected.output_data?.report?.markdown && (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-800">
                    {selected.output_data.report.markdown}
                  </pre>
                </div>
              )}

              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Tool Activity Audit Trace
                </h4>
                <div className="mt-2 space-y-1.5">
                  {(selected.output_data?.tool_activity ?? []).map((act, idx) => (
                    <div
                      key={idx}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-slate-200 px-3 py-2 text-xs"
                    >
                      <span className="font-mono font-medium text-slate-900">{act.tool_name}</span>
                      <span className="text-slate-600">{act.output_summary || act.error}</span>
                      <StatusBadge status={act.status} />
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </section>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900">Registered Enterprise Tool Allowlist</h3>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {tools.map((t) => (
            <div key={t.name} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono font-semibold text-slate-900">{t.name}</span>
                {t.requires_approval && (
                  <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-medium text-amber-800">
                    Approval
                  </span>
                )}
              </div>
              <p className="mt-1 text-slate-600">{t.description}</p>
              <p className="mt-1.5 font-mono text-[10px] text-slate-500">
                perm: {t.required_permission} • timeout: {t.timeout_seconds}s
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
