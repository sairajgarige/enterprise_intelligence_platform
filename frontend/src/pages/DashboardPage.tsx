import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  ArrowUpRight,
  Bot,
  Cpu,
  Database,
  FileText,
  GitBranch,
  MessageSquareText,
  RefreshCw,
  Server,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "../api/client";
import { fetchHealthCheck, fetchSystemInfo } from "../api/health";
import { fetchAuditLogs } from "../api/organizations";
import { listConversations } from "../api/rag";
import { MetricCard } from "../components/MetricCard";
import { NexoraRoleDashboard } from "../components/NexoraRoleDashboard";
import { StatusBadge } from "../components/StatusBadge";
import { Button, ChartCard, EmptyState } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import {
  CHART_COLORS,
  DARK_AXIS_LINE,
  DARK_AXIS_TICK,
  DARK_TOOLTIP_STYLE,
  SENTIMENT_CHART_COLORS,
} from "../lib/chartTheme";
import type {
  HealthCheckResponse,
  HealthProbeSample,
  PlatformInfoResponse,
} from "../types/api";
import type { AuditLogItem } from "../types/auth";
import type { ModelCatalogResponse } from "../types/ml";
import type { CustomerAnalytics } from "../types/nlp";

interface PlatformKPIs {
  documents: number;
  tickets: number;
  high_priority_tickets: number;
  open_anomalies: number;
  predictions: number;
  workflows: number;
}

const MAX_SAMPLES = 20;

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  if (user?.organization.slug === "nexora-demo") {
    return <NexoraRoleDashboard />;
  }
  return <StandardDashboardPage />;
};

const StandardDashboardPage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const [health, setHealth] = useState<HealthCheckResponse | null>(null);
  const [systemInfo, setSystemInfo] = useState<PlatformInfoResponse | null>(null);
  const [kpis, setKpis] = useState<PlatformKPIs | null>(null);
  const [conversationCount, setConversationCount] = useState<number | null>(null);
  const [customerAnalytics, setCustomerAnalytics] = useState<CustomerAnalytics | null>(null);
  const [mlCatalog, setMlCatalog] = useState<ModelCatalogResponse | null>(null);
  const [recentEvents, setRecentEvents] = useState<AuditLogItem[]>([]);
  const [samples, setSamples] = useState<HealthProbeSample[]>([]);
  const [pendingApprovals, setPendingApprovals] = useState<number>(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadExecutiveData = useCallback(async () => {
    setLoading(true);
    setError(null);
    const label = new Date().toLocaleTimeString([], {
      hour12: false,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });

    try {
      const canAudit = hasPermission("audit:read");
      const canConvo = hasPermission("conversations:read");

      const [healthRes, infoRes, kpiRes, nlpRes, mlRes, wfRes, convRes, auditRes] =
        await Promise.allSettled([
          fetchHealthCheck(),
          fetchSystemInfo(),
          apiClient.get<PlatformKPIs>("/decision/kpis"),
          apiClient.get<CustomerAnalytics>("/nlp/analytics"),
          apiClient.get<ModelCatalogResponse>("/ml/models"),
          apiClient.get<Array<{ output_data?: { approval_status?: string } }>>("/agents/workflows"),
          canConvo ? listConversations() : Promise.resolve([]),
          canAudit ? fetchAuditLogs({ limit: 6 }) : Promise.resolve({ items: [], total: 0 }),
        ]);

      if (healthRes.status === "fulfilled") {
        setHealth(healthRes.value.data);
        setSamples((prev) => [
          ...prev.slice(-(MAX_SAMPLES - 1)),
          {
            timestamp: label,
            apiLatencyMs: healthRes.value.roundTripMs,
            dbLatencyMs: healthRes.value.data.dependencies.database?.latency_ms ?? null,
            status: healthRes.value.data.status,
          },
        ]);
      }
      if (infoRes.status === "fulfilled") setSystemInfo(infoRes.value);
      if (kpiRes.status === "fulfilled") setKpis(kpiRes.value.data);
      if (nlpRes.status === "fulfilled") setCustomerAnalytics(nlpRes.value.data);
      if (mlRes.status === "fulfilled") setMlCatalog(mlRes.value.data);
      if (wfRes.status === "fulfilled") {
        const count = wfRes.value.data.filter(
          (w) => w.output_data?.approval_status === "pending"
        ).length;
        setPendingApprovals(count);
      }
      if (convRes.status === "fulfilled" && canConvo) {
        setConversationCount(convRes.value.length);
      }
      if (auditRes.status === "fulfilled" && canAudit) {
        setRecentEvents(auditRes.value.items);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load executive metrics.");
    } finally {
      setLoading(false);
    }
  }, [hasPermission]);

  useEffect(() => {
    void loadExecutiveData();
  }, [loadExecutiveData]);

  const dbDep = health?.dependencies?.database;
  const sentimentData = Object.entries(customerAnalytics?.sentiment_distribution ?? {}).map(
    ([name, value]) => ({ name, value })
  );
  const categoryData = Object.entries(customerAnalytics?.category_distribution ?? {}).map(
    ([name, value]) => ({ name, value })
  );
  const championModels = Object.values(mlCatalog?.models ?? {});
  const formattedDate = new Date().toLocaleDateString(undefined, {
    weekday: "long",
    month: "short",
    day: "numeric",
    year: "numeric",
  });

  return (
    <div className="space-y-6">
      {/* Command Center Welcome Header */}
      <section className="relative overflow-hidden rounded-2xl border border-line bg-surface-card p-6 sm:p-7">
        <div
          className="pointer-events-none absolute inset-0 eip-subtle-grid opacity-45"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-violet-600/15 blur-3xl"
          aria-hidden="true"
        />
        <div className="relative flex flex-wrap items-end justify-between gap-5">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-line bg-surface-elevated/80 px-2.5 py-1 text-[11px] font-medium text-ink-secondary">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              {user?.organization.name ?? "Workspace"} • {formattedDate}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-ink-primary sm:text-3xl">
              Enterprise Intelligence
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-ink-secondary">
              Your organization&apos;s intelligence, operations, and predictive insights in one place.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              to="/assistant"
              className="inline-flex items-center gap-2 rounded-lg bg-violet-600 px-3.5 py-2 text-sm font-medium text-white transition hover:bg-violet-500"
            >
              <Sparkles className="h-4 w-4" />
              Ask Assistant
            </Link>
            <Button
              variant="secondary"
              onClick={() => void loadExecutiveData()}
              loading={loading}
              icon={<RefreshCw className="h-3.5 w-3.5" />}
            >
              Refresh
            </Button>
          </div>
        </div>
      </section>

      {error && <div className="eip-alert-error">{error}</div>}

      {pendingApprovals > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-500/[0.07] px-5 py-3.5 text-sm text-amber-200">
          <span>
            <strong className="text-amber-100">{pendingApprovals}</strong> autonomous agent
            workflow action{pendingApprovals > 1 ? "s are" : " is"} paused awaiting human approval.
          </span>
          <Link
            to="/approvals"
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/15 px-3 py-1.5 text-xs font-medium text-amber-100 transition hover:bg-amber-500/25"
          >
            Review Approvals <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* 6 Distinctive KPI Tiles */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <MetricCard
          title="Total Documents"
          value={kpis ? String(kpis.documents) : "—"}
          subtitle="Indexed in org store"
          icon={FileText}
          accent="violet"
        />
        <MetricCard
          title="AI Queries"
          value={conversationCount !== null ? String(conversationCount) : "—"}
          subtitle="Saved RAG threads"
          icon={Bot}
          accent="cyan"
        />
        <MetricCard
          title="Active Predictions"
          value={kpis ? String(kpis.predictions) : "—"}
          subtitle={`${championModels.length} champion models`}
          icon={Cpu}
          accent="emerald"
        />
        <MetricCard
          title="Customer Tickets"
          value={kpis ? String(kpis.tickets) : "—"}
          subtitle={
            kpis ? `${kpis.high_priority_tickets} high-priority` : "NLP analyzed"
          }
          icon={MessageSquareText}
          accent="neutral"
        />
        <MetricCard
          title="Detected Anomalies"
          value={kpis ? String(kpis.open_anomalies) : "—"}
          subtitle="Open deviations"
          icon={AlertOctagon}
          accent={kpis && kpis.open_anomalies > 0 ? "coral" : "neutral"}
        />
        <MetricCard
          title="Active Workflows"
          value={kpis ? String(kpis.workflows) : "—"}
          subtitle={
            pendingApprovals > 0 ? `${pendingApprovals} awaiting review` : "No pending gates"
          }
          icon={GitBranch}
          accent={pendingApprovals > 0 ? "amber" : "violet"}
        />
      </div>

      {/* Main Analytics Composition */}
      <div className="grid gap-5 lg:grid-cols-12">
        <ChartCard
          title="API & Telemetry Latency"
          subtitle="Live round-trip probe latency in milliseconds"
          className="lg:col-span-5"
          action={<Activity className="h-4 w-4 text-violet-400" />}
        >
          <div className="h-60">
            {samples.length === 0 ? (
              <EmptyState compact title="Awaiting live probe…" description="Refresh to record a sample." />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={samples} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                  <defs>
                    <linearGradient id="eipLatencyFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={CHART_COLORS.violet} stopOpacity={0.32} />
                      <stop offset="100%" stopColor={CHART_COLORS.violet} stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                  <XAxis dataKey="timestamp" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis unit="ms" tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                  <Area
                    type="monotone"
                    dataKey="apiLatencyMs"
                    name="API RTT (ms)"
                    stroke={CHART_COLORS.violet}
                    strokeWidth={2}
                    fill="url(#eipLatencyFill)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </ChartCard>

        <ChartCard
          title="Customer Sentiment"
          subtitle="Live NLP distribution across analyzed tickets"
          className="lg:col-span-3"
        >
          <div className="h-60">
            {sentimentData.length === 0 ? (
              <EmptyState
                compact
                icon={MessageSquareText}
                title="No tickets yet"
                description="Analyze a ticket to populate sentiment telemetry."
                action={
                  <Link
                    to="/customer-intelligence"
                    className="text-xs font-medium text-violet-400 hover:text-violet-300"
                  >
                    Open Customer Intelligence →
                  </Link>
                }
              />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={sentimentData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={48}
                    outerRadius={76}
                    paddingAngle={3}
                    stroke="none"
                  >
                    {sentimentData.map((s) => (
                      <Cell key={s.name} fill={SENTIMENT_CHART_COLORS[s.name] ?? CHART_COLORS.violet} />
                    ))}
                  </Pie>
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          {sentimentData.length > 0 && (
            <div className="mt-1 flex flex-wrap justify-center gap-3 text-[11px] text-ink-secondary">
              {sentimentData.map((s) => (
                <span key={s.name} className="inline-flex items-center gap-1.5 capitalize">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: SENTIMENT_CHART_COLORS[s.name] ?? CHART_COLORS.violet }}
                  />
                  {s.name}: <span className="font-mono text-ink-primary">{s.value}</span>
                </span>
              ))}
            </div>
          )}
        </ChartCard>

        <ChartCard
          title="Complaint Categories"
          subtitle="Volume breakdown from 6-class classifier"
          className="lg:col-span-4"
        >
          <div className="h-60">
            {categoryData.length === 0 ? (
              <EmptyState compact title="No category volume yet" description="Populates automatically on ticket ingest." />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryData} layout="vertical" margin={{ left: 10, right: 12 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis type="category" dataKey="name" width={115} tick={{ fill: "#A1A1AA", fontSize: 10.5 }} axisLine={false} tickLine={false} />
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                  <Bar dataKey="value" name="Tickets" fill={CHART_COLORS.cyan} radius={[0, 6, 6, 0]} barSize={16} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </ChartCard>
      </div>

      {/* Infrastructure & Recent Activity Split */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-7">
          {/* System Health Row */}
          <div className="grid gap-4 sm:grid-cols-3">
            <MetricCard
              title="Backend API"
              value={health ? `v${health.version}` : "Offline"}
              subtitle={systemInfo ? `Phase ${systemInfo.implemented_phase} • ${systemInfo.environment}` : "—"}
              icon={Server}
              badge={<StatusBadge status={health?.status ?? "unreachable"} />}
            />
            <MetricCard
              title="Database Engine"
              value={dbDep?.backend ? dbDep.backend.toUpperCase() : "—"}
              subtitle={dbDep?.latency_ms != null ? `SELECT 1: ${dbDep.latency_ms} ms` : dbDep?.detail ?? "—"}
              icon={Database}
              badge={<StatusBadge status={dbDep?.status ?? "not_configured"} />}
            />
            <MetricCard
              title="ML Registry"
              value={String(championModels.length)}
              subtitle="MLflow-tracked tasks"
              icon={Cpu}
              badge={<StatusBadge status={championModels.length > 0 ? "ready" : "planned"} />}
            />
          </div>

          {/* Champion Models Snapshot */}
          <section className="eip-panel overflow-hidden">
            <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
              <div>
                <h3 className="text-sm font-semibold text-ink-primary">Active Champion Models</h3>
                <p className="text-xs text-ink-muted">Trained on versioned public datasets</p>
              </div>
              <Link
                to="/monitoring"
                className="inline-flex items-center gap-1 text-xs font-medium text-violet-400 hover:text-violet-300"
              >
                Monitoring <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line-subtle text-xs">
                <thead className="eip-table-head">
                  <tr>
                    <th className="px-5 py-2.5">Task</th>
                    <th className="px-5 py-2.5">Champion</th>
                    <th className="px-5 py-2.5">Metric</th>
                    <th className="px-5 py-2.5 text-right">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {championModels.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-5 py-8 text-center text-ink-muted">
                        No models loaded in catalog.
                      </td>
                    </tr>
                  ) : (
                    championModels.map((m) => (
                      <tr key={m.task_key} className="transition hover:bg-white/[0.02]">
                        <td className="px-5 py-3 font-medium text-ink-primary">{m.display_name}</td>
                        <td className="px-5 py-3 font-mono text-violet-300">{m.champion_model}</td>
                        <td className="px-5 py-3 font-mono text-ink-muted">{m.selection_metric}</td>
                        <td className="px-5 py-3 text-right font-mono font-semibold text-ink-primary tabular-nums">
                          {m.champion_score}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>

        {/* Right: Recent Activity Timeline + Intelligence Shortcuts */}
        <div className="space-y-5 lg:col-span-5">
          <section className="eip-panel p-5">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-violet-400" />
                <h3 className="text-sm font-semibold text-ink-primary">Recent Activity</h3>
              </div>
              {hasPermission("audit:read") && (
                <Link to="/audit-logs" className="text-xs font-medium text-violet-400 hover:text-violet-300">
                  View all →
                </Link>
              )}
            </div>

            {recentEvents.length === 0 ? (
              <EmptyState
                compact
                title="No recent audit events"
                description={
                  hasPermission("audit:read")
                    ? "Activity across auth, docs, and workflows appears here."
                    : "Audit stream requires audit:read permission."
                }
              />
            ) : (
              <ol className="relative space-y-3 border-l border-line pl-4">
                {recentEvents.map((ev) => (
                  <li key={ev.id} className="relative">
                    <span
                      className={`absolute -left-[21px] top-1.5 h-2 w-2 rounded-full ring-4 ring-surface-card ${
                        ev.outcome === "success"
                          ? "bg-emerald-400"
                          : ev.outcome === "denied"
                          ? "bg-amber-400"
                          : "bg-rose-400"
                      }`}
                    />
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate font-mono text-xs font-medium text-ink-primary">
                          {ev.action}
                        </p>
                        <p className="text-[11px] text-ink-muted">
                          {ev.resource_type}
                          {ev.resource_id ? ` • ${ev.resource_id.slice(0, 8)}` : ""}
                        </p>
                      </div>
                      <span className="shrink-0 font-mono text-[10px] text-ink-muted">
                        {new Date(ev.created_at).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </span>
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </section>

          <section className="eip-panel p-5">
            <h3 className="mb-3 text-sm font-semibold text-ink-primary">Intelligence Insights</h3>
            <div className="grid gap-2.5 sm:grid-cols-2">
              {[
                {
                  to: "/models",
                  title: "Forecasting & SHAP",
                  desc: "Inspect sales & workload intervals",
                  icon: Cpu,
                },
                {
                  to: "/anomalies",
                  title: "Anomaly Monitor",
                  desc: "Review NAB-calibrated detectors",
                  icon: AlertOctagon,
                },
                {
                  to: "/decision",
                  title: "Staffing Optimizer",
                  desc: "Run HiGHS LP capacity planning",
                  icon: ArrowUpRight,
                },
                {
                  to: "/workflows",
                  title: "Agent Orchestrator",
                  desc: "Execute LangGraph workflows",
                  icon: GitBranch,
                },
              ].map(({ to, title, desc, icon: Icon }) => (
                <Link
                  key={to}
                  to={to}
                  className="group rounded-xl border border-line-subtle bg-surface-secondary/70 p-3 transition hover:border-violet-500/30 hover:bg-surface-elevated"
                >
                  <div className="flex items-center justify-between">
                    <Icon className="h-4 w-4 text-violet-400" />
                    <ArrowUpRight className="h-3.5 w-3.5 text-ink-muted transition group-hover:text-violet-300" />
                  </div>
                  <p className="mt-2 text-xs font-medium text-ink-primary">{title}</p>
                  <p className="mt-0.5 text-[11px] text-ink-muted">{desc}</p>
                </Link>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};
