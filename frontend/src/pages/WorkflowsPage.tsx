import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  GitBranch,
  Play,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { apiClient } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { Button, EmptyState, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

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

const GRAPH_NODES = [
  "Request Understanding",
  "Knowledge Retrieval",
  "Data Analysis",
  "Reporting",
  "Execution Gate",
];

export const WorkflowsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { notify } = useToast();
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
      notify({
        title: "Workflow completed",
        description: data.output_data?.approval_status === "pending" ? "Paused at approval gate" : data.status,
        variant: "success",
      });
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
      notify({
        title: decision === "approve" ? "Workflow approved" : "Workflow rejected",
        variant: decision === "approve" ? "success" : "warning",
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval action failed.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Automation • LangGraph Orchestrator"
        title="AI Agents & Workflows"
        description="Stateful 5-node workflow execution with allowlisted tools, server-side RBAC checks, and human-in-the-loop approval gates."
        actions={
          <Button
            variant="secondary"
            onClick={() => void loadData()}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
        }
      />

      {error && <div className="eip-alert-error">{error}</div>}

      {/* Visual 5-Node Pipeline Strip */}
      <section className="eip-panel p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          {GRAPH_NODES.map((node, idx) => {
            const active = Boolean(selected);
            const isGate = idx === GRAPH_NODES.length - 1;
            const pendingGate =
              isGate && selected?.output_data?.approval_status === "pending";
            return (
              <React.Fragment key={node}>
                <div
                  className={`flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                    pendingGate
                      ? "border-amber-500/35 bg-amber-500/10 text-amber-200"
                      : active
                      ? "border-violet-500/25 bg-violet-500/[0.07] text-ink-primary"
                      : "border-line bg-surface-secondary text-ink-secondary"
                  }`}
                >
                  <span
                    className={`flex h-4 w-4 items-center justify-center rounded-full font-mono text-[10px] ${
                      pendingGate
                        ? "bg-amber-500/25 text-amber-200"
                        : active
                        ? "bg-violet-500/25 text-violet-200"
                        : "bg-white/[0.06] text-ink-muted"
                    }`}
                  >
                    {idx + 1}
                  </span>
                  {node}
                </div>
                {idx < GRAPH_NODES.length - 1 && (
                  <span className="hidden h-px flex-1 bg-line lg:block" aria-hidden="true" />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </section>

      {canExecute && (
        <section className="eip-panel p-5">
          <div className="mb-3 flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-violet-400" />
            <h3 className="text-sm font-semibold text-ink-primary">Launch Agent Workflow</h3>
          </div>
          <form onSubmit={handleRun} className="flex flex-wrap gap-2.5">
            <input
              type="text"
              value={requestText}
              onChange={(e) => setRequestText(e.target.value)}
              className="eip-input min-w-[260px] flex-1"
            />
            <Button
              type="submit"
              variant="primary"
              loading={running}
              icon={<Play className="h-3.5 w-3.5" />}
            >
              {running ? "Running graph…" : "Run Workflow"}
            </Button>
          </form>
        </section>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        <section className="eip-panel p-4 lg:col-span-4">
          <h3 className="mb-3 px-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-ink-muted">
            Execution History ({workflows.length})
          </h3>
          <div className="space-y-2">
            {workflows.length === 0 ? (
              <EmptyState compact title="No workflow runs yet" />
            ) : (
              workflows.map((wf) => {
                const isSelected = selected?.id === wf.id;
                return (
                  <button
                    key={wf.id}
                    type="button"
                    onClick={() => setSelected(wf)}
                    className={`w-full rounded-xl border p-3.5 text-left transition ${
                      isSelected
                        ? "border-violet-500/45 bg-violet-500/[0.08]"
                        : "border-line bg-surface-secondary/50 hover:border-line-strong hover:bg-surface-elevated"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <StatusBadge
                        status={
                          wf.output_data?.approval_status === "pending"
                            ? "pending"
                            : wf.status
                        }
                      />
                      <span className="font-mono text-[10px] text-ink-muted">
                        {new Date(wf.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                    <p className="mt-2 line-clamp-2 text-xs font-medium text-ink-primary">
                      {wf.input_data.request}
                    </p>
                  </button>
                );
              })
            )}
          </div>
        </section>

        <section className="eip-panel space-y-5 p-6 lg:col-span-8">
          {!selected ? (
            <EmptyState
              icon={GitBranch}
              title="Select a workflow execution"
              description="Inspect generated reports, approval gates, and complete tool activity audit traces."
            />
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4">
                <div>
                  <h3 className="text-base font-semibold text-ink-primary">
                    {selected.output_data?.report?.title ?? "Workflow Execution Details"}
                  </h3>
                  <p className="mt-1 text-xs text-ink-secondary">
                    {selected.output_data?.final_message}
                  </p>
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
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/[0.07] p-4 text-xs">
                  <div className="flex items-center gap-2 font-semibold text-amber-200">
                    <ShieldCheck className="h-4 w-4 text-amber-400" />
                    Human Approval Required
                  </div>
                  <p className="mt-1.5 text-amber-100/90">
                    Proposed action:{" "}
                    <code className="rounded bg-black/30 px-1.5 py-0.5 font-mono text-amber-200">
                      {selected.output_data.proposed_action?.action_type}
                    </code>{" "}
                    → <strong>{selected.output_data.proposed_action?.target}</strong>
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <input
                      type="text"
                      value={approvalComment}
                      onChange={(e) => setApprovalComment(e.target.value)}
                      placeholder="Optional approval comment…"
                      className="eip-input flex-1 py-1.5 text-xs"
                    />
                    <Button
                      variant="primary"
                      size="sm"
                      className="border-emerald-500/40 bg-emerald-600 hover:bg-emerald-500"
                      onClick={() => void handleDecision(selected.id, "approve")}
                      icon={<CheckCircle2 className="h-3.5 w-3.5" />}
                    >
                      Approve &amp; Execute
                    </Button>
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={() => void handleDecision(selected.id, "reject")}
                      icon={<XCircle className="h-3.5 w-3.5" />}
                    >
                      Reject
                    </Button>
                  </div>
                </div>
              )}

              {selected.output_data?.report?.markdown && (
                <div className="rounded-xl border border-line bg-surface-secondary p-4">
                  <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-ink-secondary">
                    {selected.output_data.report.markdown}
                  </pre>
                </div>
              )}

              <div>
                <h4 className="eip-label mb-2.5">Tool Activity Audit Trace</h4>
                <div className="space-y-2">
                  {(selected.output_data?.tool_activity ?? []).map((act, idx) => (
                    <div
                      key={idx}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-line bg-surface-secondary/60 px-3.5 py-2.5 text-xs"
                    >
                      <span className="font-mono font-medium text-violet-300">
                        {act.tool_name}
                      </span>
                      <span className="min-w-0 flex-1 truncate text-ink-secondary">
                        {act.output_summary || act.error}
                      </span>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[10.5px] text-ink-muted">
                          {act.duration_ms} ms
                        </span>
                        <StatusBadge status={act.status} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </section>
      </div>

      <section className="eip-panel p-6">
        <h3 className="text-sm font-semibold text-ink-primary">
          Registered Enterprise Tool Allowlist
        </h3>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {tools.map((t) => (
            <div
              key={t.name}
              className="rounded-xl border border-line bg-surface-secondary/60 p-4 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono font-medium text-ink-primary">{t.name}</span>
                {t.requires_approval && (
                  <span className="rounded-md bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-medium text-amber-300 ring-1 ring-inset ring-amber-500/25">
                    Approval
                  </span>
                )}
              </div>
              <p className="mt-1.5 leading-relaxed text-ink-secondary">{t.description}</p>
              <p className="mt-2 font-mono text-[10px] text-ink-muted">
                perm: {t.required_permission} • timeout: {t.timeout_seconds}s
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
