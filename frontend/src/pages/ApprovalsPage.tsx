import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, ShieldCheck, XCircle } from "lucide-react";
import { apiClient } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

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
      await loadApprovals();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval action failed.");
    }
  };

  const pending = workflows.filter((w) => w.output_data?.approval_status === "pending");
  const history = workflows.filter((w) => w.output_data?.approval_status !== "pending");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Workflow Approvals
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Human-in-the-loop gate for consequential AI agent actions (emails, record mutations,
            exports, external workflows).
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadApprovals()}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-4 w-4" /> Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      <section className="space-y-3">
        <h3 className="text-sm font-semibold text-slate-900">
          Pending Approval Queue ({pending.length})
        </h3>
        {pending.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-xs text-slate-500">
            No workflow actions are currently waiting for approval.
          </div>
        ) : (
          pending.map((wf) => (
            <div
              key={wf.id}
              className="rounded-xl border border-amber-200 bg-white p-5 shadow-sm"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-amber-600" />
                    <span className="text-sm font-semibold text-slate-900">
                      {wf.output_data?.report?.title ?? "Agent Action Request"}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    Request: {wf.input_data.request}
                  </p>
                  <p className="mt-1 text-xs text-amber-800">
                    Action: <code>{wf.output_data?.proposed_action?.action_type}</code> →{" "}
                    <strong>{wf.output_data?.proposed_action?.target}</strong>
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
                    className="min-w-[200px] flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => void handleDecision(wf.id, "approve")}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-700"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDecision(wf.id, "reject")}
                    className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-rose-700"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              )}
            </div>
          ))
        )}
      </section>

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-100 px-6 py-4">
          <h3 className="text-sm font-semibold text-slate-900">
            Decision History ({history.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left uppercase text-slate-500">
              <tr>
                <th className="px-5 py-2.5">Timestamp</th>
                <th className="px-5 py-2.5">Action</th>
                <th className="px-5 py-2.5">Decision</th>
                <th className="px-5 py-2.5">Reviewer</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-5 py-6 text-center text-slate-500">
                    No processed approvals yet.
                  </td>
                </tr>
              ) : (
                history.map((wf) => (
                  <tr key={wf.id}>
                    <td className="px-5 py-3 font-mono text-slate-600">
                      {new Date(wf.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3 font-mono">
                      {wf.output_data?.proposed_action?.action_type ?? "—"}
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={wf.output_data?.approval_status ?? wf.status} />
                    </td>
                    <td className="px-5 py-3 text-slate-700">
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
