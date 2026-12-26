import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, ShieldCheck, XCircle } from "lucide-react";
import { apiClient } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { Button, EmptyState, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

interface ApprovalWorkflow {
  id: string;
  status: string;
  input_data: { request?: string };
  output_data: {
    approval_required?: boolean;
    approval_status?: string;
    approved_by?: string;
    approval_comment?: string;
    proposed_action?: {
      action_type: string;
      target: string;
      payload_summary: string;
    };
    report?: {
      title: string;
      markdown: string;
    };
    final_message?: string;
  } | null;
  created_at: string;
}

export const ApprovalsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { notify } = useToast();
  const canApprove = hasPermission("workflows:execute");

  const [workflows, setWorkflows] = useState<ApprovalWorkflow[]>([]);
  const [comments, setComments] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadApprovals = useCallback(async () => {
    setError(null);
    try {
      const { data } = await apiClient.get<ApprovalWorkflow[]>("/agents/workflows");
      setWorkflows(data.filter((w) => w.output_data?.approval_required));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load approval queue.");
    }
  }, []);

  useEffect(() => {
    void loadApprovals();
  }, [loadApprovals]);

  const handleDecision = async (wfId: string, decision: "approve" | "reject") => {
    setError(null);
    setMessage(null);
    try {
      await apiClient.post(`/agents/workflows/${wfId}/approval`, {
        decision,
        comment: comments[wfId] || undefined,
      });
      setMessage(`Workflow ${decision === "approve" ? "approved & executed" : "rejected"}.`);
      notify({
        title: decision === "approve" ? "Action approved" : "Action rejected",
        variant: decision === "approve" ? "success" : "warning",
      });
      await loadApprovals();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval action failed.");
    }
  };

  const pending = workflows.filter((w) => w.output_data?.approval_status === "pending");
  const history = workflows.filter((w) => w.output_data?.approval_status !== "pending");

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Automation • Governance Gate"
        title="Workflow Approvals"
        description="Human-in-the-loop review queue for consequential AI agent actions including outbound emails, record mutations, and exports."
        actions={
          <Button
            variant="secondary"
            onClick={() => void loadApprovals()}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
        }
      />

      {error && <div className="eip-alert-error">{error}</div>}
      {message && <div className="eip-alert-success">{message}</div>}

      <section className="space-y-3">
        <h3 className="text-sm font-semibold text-ink-primary">
          Pending Approval Queue ({pending.length})
        </h3>
        {pending.length === 0 ? (
          <EmptyState
            icon={ShieldCheck}
            title="All caught up"
            description="No AI agent actions are currently paused awaiting human approval."
          />
        ) : (
          pending.map((wf) => (
            <div
              key={wf.id}
              className="rounded-xl border border-amber-500/30 bg-surface-card p-5 shadow-panel"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-amber-400" />
                    <span className="text-sm font-semibold text-ink-primary">
                      {wf.output_data?.report?.title ?? "Agent Action Request"}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-ink-secondary">
                    Request: {wf.input_data.request}
                  </p>
                  <p className="mt-1.5 text-xs text-amber-200">
                    Action:{" "}
                    <code className="rounded bg-amber-500/15 px-1.5 py-0.5 font-mono text-amber-200">
                      {wf.output_data?.proposed_action?.action_type}
                    </code>{" "}
                    → <strong>{wf.output_data?.proposed_action?.target}</strong>
                  </p>
                </div>
                <StatusBadge status="pending" />
              </div>

              {canApprove && (
                <div className="mt-4 flex flex-wrap gap-2">
                  <input
                    type="text"
                    value={comments[wf.id] ?? ""}
                    onChange={(e) =>
                      setComments((prev) => ({ ...prev, [wf.id]: e.target.value }))
                    }
                    placeholder="Add review comment…"
                    className="eip-input min-w-[200px] flex-1 py-1.5 text-xs"
                  />
                  <Button
                    variant="primary"
                    size="sm"
                    className="border-emerald-500/40 bg-emerald-600 hover:bg-emerald-500"
                    onClick={() => void handleDecision(wf.id, "approve")}
                    icon={<CheckCircle2 className="h-3.5 w-3.5" />}
                  >
                    Approve
                  </Button>
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => void handleDecision(wf.id, "reject")}
                    icon={<XCircle className="h-3.5 w-3.5" />}
                  >
                    Reject
                  </Button>
                </div>
              )}
            </div>
          ))
        )}
      </section>

      <section className="eip-panel overflow-hidden">
        <div className="border-b border-line px-5 py-3.5">
          <h3 className="text-sm font-semibold text-ink-primary">
            Decision History ({history.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line-subtle text-xs">
            <thead className="eip-table-head">
              <tr>
                <th className="px-5 py-2.5">Timestamp</th>
                <th className="px-5 py-2.5">Action</th>
                <th className="px-5 py-2.5">Decision</th>
                <th className="px-5 py-2.5">Reviewer</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line-subtle">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-8 text-center text-ink-muted">
                    No processed approvals yet.
                  </td>
                </tr>
              ) : (
                history.map((wf) => (
                  <tr key={wf.id} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-3 font-mono text-ink-muted">
                      {new Date(wf.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3 font-mono text-violet-300">
                      {wf.output_data?.proposed_action?.action_type ?? "—"}
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={wf.output_data?.approval_status ?? wf.status} />
                    </td>
                    <td className="px-5 py-3 text-ink-secondary">
                      {wf.output_data?.approved_by ?? "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};
