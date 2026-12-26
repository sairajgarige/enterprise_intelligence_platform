import React, { useCallback, useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { fetchAuditLogs } from "../api/organizations";
import { StatusBadge } from "../components/StatusBadge";
import { Button, EmptyState, PageHeader } from "../components/ui";
import type { AuditLogItem } from "../types/auth";

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [actionFilter, setActionFilter] = useState("");
  const [outcomeFilter, setOutcomeFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const page = await fetchAuditLogs({
        action: actionFilter || undefined,
        outcome: outcomeFilter || undefined,
        limit: 50,
      });
      setLogs(page.items);
      setTotal(page.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load audit logs.");
    } finally {
      setLoading(false);
    }
  }, [actionFilter, outcomeFilter]);

  useEffect(() => {
    void loadLogs();
  }, [loadLogs]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Management • Security & Compliance"
        title="Audit Logs"
        description="Tenant-isolated immutable trail recording authentication, RBAC, document, ML, and workflow events."
        actions={
          <Button
            variant="secondary"
            loading={loading}
            onClick={() => void loadLogs()}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
        }
      />

      {error && <div className="eip-alert-error">{error}</div>}

      <div className="flex flex-wrap items-center gap-3">
        <input
          type="text"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          placeholder="Filter by action (e.g. auth.login)"
          className="eip-input w-64 py-1.5 text-xs"
        />
        <select
          value={outcomeFilter}
          onChange={(e) => setOutcomeFilter(e.target.value)}
          className="eip-select py-1.5 text-xs"
        >
          <option value="">All outcomes</option>
          <option value="success">Success</option>
          <option value="failure">Failure</option>
          <option value="denied">Denied</option>
        </select>
        <span className="font-mono text-xs text-ink-muted">{total} total records</span>
      </div>

      <section className="eip-panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line-subtle text-sm">
            <thead className="eip-table-head">
              <tr>
                <th className="px-5 py-3">Timestamp</th>
                <th className="px-5 py-3">Action</th>
                <th className="px-5 py-3">Resource</th>
                <th className="px-5 py-3">Outcome</th>
                <th className="px-5 py-3 text-right">IP</th>
              </tr>
            </thead>
            <tbody className="eip-table-body">
              {logs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-8">
                    <EmptyState
                      compact
                      icon={ShieldCheck}
                      title="No audit records match the filter"
                    />
                  </td>
                </tr>
              ) : (
                logs.map((item) => (
                  <tr key={item.id} className="hover:bg-white/[0.02]">
                    <td className="whitespace-nowrap px-5 py-3 font-mono text-xs text-ink-muted">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3 font-mono text-xs font-medium text-violet-300">
                      {item.action}
                    </td>
                    <td className="px-5 py-3 font-mono text-xs text-ink-secondary">
                      {item.resource_type}
                      {item.resource_id ? `:${item.resource_id.slice(0, 8)}` : ""}
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={item.outcome} />
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-xs text-ink-muted">
                      {item.ip_address ?? "—"}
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
