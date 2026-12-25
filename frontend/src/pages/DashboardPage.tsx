import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  Cpu,
  Database,
  FileText,
  GitBranch,
  MessageSquareText,
  RefreshCw,
  Server,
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
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import type {
  HealthCheckResponse,
  HealthProbeSample,
  PlatformInfoResponse,
} from "../types/api";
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

const SENTIMENT_COLORS: Record<string, string> = {
  positive: "#059669",
  neutral: "#64748b",
  negative: "#e11d48",
};

const MAX_SAMPLES = 20;

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [health, setHealth] = useState<HealthCheckResponse | null>(null);
  const [systemInfo, setSystemInfo] = useState<PlatformInfoResponse | null>(null);
  const [kpis, setKpis] = useState<PlatformKPIs | null>(null);
  const [customerAnalytics, setCustomerAnalytics] = useState<CustomerAnalytics | null>(null);
  const [mlCatalog, setMlCatalog] = useState<ModelCatalogResponse | null>(null);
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
      const [healthRes, infoRes, kpiRes, nlpRes, mlRes, wfRes] = await Promise.allSettled([
        fetchHealthCheck(),
        fetchSystemInfo(),
        apiClient.get<PlatformKPIs>("/decision/kpis"),
        apiClient.get<CustomerAnalytics>("/nlp/analytics"),
        apiClient.get<ModelCatalogResponse>("/ml/models"),
        apiClient.get<Array<{ output_data?: { approval_status?: string } }>>("/agents/workflows"),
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
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load executive metrics.");
    } finally {
      setLoading(false);
    }
  }, []);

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

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Executive Overview Dashboard
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Live telemetry and organization-scoped KPIs for{" "}
            <strong>{user?.organization.name}</strong>. Zero synthetic or hardcoded analytics.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadExecutiveData()}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh Dashboard
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Primary KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          title="Knowledge Documents"
          value={kpis ? String(kpis.documents) : "—"}
          subtitle="Indexed & authorized in this organization"
          icon={FileText}
        />
        <MetricCard
          title="Customer Tickets"
          value={kpis ? String(kpis.tickets) : "—"}
          subtitle={
            kpis ? `${kpis.high_priority_tickets} high-priority case(s)` : "NLP analyzed tickets"
          }
          icon={MessageSquareText}
        />
        <MetricCard
          title="Open Anomaly Alerts"
          value={kpis ? String(kpis.open_anomalies) : "—"}
          subtitle="Operational deviations awaiting review"
          icon={AlertOctagon}
        />
        <MetricCard
          title="Workflows & Predictions"
          value={kpis ? `${kpis.workflows} / ${kpis.predictions}` : "—"}
          subtitle={
            pendingApprovals > 0
              ? `${pendingApprovals} awaiting human approval`
              : "No pending approvals"
          }
          icon={GitBranch}
        />
      </div>

      {pendingApprovals > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-5 py-3.5 text-sm text-amber-900">
          <span>
            <strong>{pendingApprovals}</strong> autonomous agent workflow action(s) are paused
            awaiting human approval.
          </span>
          <Link
            to="/approvals"
            className="inline-flex items-center gap-1 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-amber-700"
          >
            Review Approvals <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* System Health Row */}
      <div className="grid gap-4 sm:grid-cols-3">
        <MetricCard
          title="Backend API"
          value={health ? `v${health.version}` : "Unavailable"}
          subtitle={systemInfo ? `Phase ${systemInfo.implemented_phase} • ${systemInfo.environment}` : ""}
          icon={Server}
          badge={<StatusBadge status={health?.status ?? "unreachable"} />}
        />
        <MetricCard
          title="Database Engine"
          value={dbDep?.backend ? dbDep.backend.toUpperCase() : "—"}
          subtitle={dbDep?.latency_ms != null ? `SELECT 1: ${dbDep.latency_ms} ms` : dbDep?.detail ?? ""}
          icon={Database}
          badge={<StatusBadge status={dbDep?.status ?? "not_configured"} />}
        />
        <MetricCard
          title="Registered ML Models"
          value={String(championModels.length)}
          subtitle="MLflow-tracked real public datasets"
          icon={Cpu}
          badge={<StatusBadge status={championModels.length > 0 ? "ready" : "planned"} />}
        />
      </div>

      {/* Live Analytics Charts */}
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">Customer Sentiment</h3>
          <div className="mt-3 h-56">
            {sentimentData.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 px-4 text-center text-xs text-slate-500">
                No tickets analyzed yet.
                <Link to="/customer-intelligence" className="mt-2 font-medium text-indigo-600">
                  Analyze first ticket →
                </Link>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={sentimentData} dataKey="value" nameKey="name" outerRadius={76} label>
                    {sentimentData.map((s) => (
                      <Cell key={s.name} fill={SENTIMENT_COLORS[s.name] ?? "#4f46e5"} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">Complaint Categories</h3>
          <div className="mt-3 h-56">
            {categoryData.length === 0 ? (
              <div className="flex h-full items-center justify-center rounded-lg border border-dashed border-slate-200 text-xs text-slate-500">
                Empty until tickets are ingested.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryData} layout="vertical" margin={{ left: 25 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="name" width={110} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#4f46e5" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Live API Latency (ms)</h3>
            <Activity className="h-4 w-4 text-indigo-600" />
          </div>
          <div className="mt-3 h-56">
            {samples.length === 0 ? (
              <div className="flex h-full items-center justify-center rounded-lg border border-dashed border-slate-200 text-xs text-slate-500">
                Awaiting live health probe…
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={samples}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="timestamp" tick={{ fontSize: 10 }} />
                  <YAxis unit="ms" tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="apiLatencyMs"
                    name="API RTT (ms)"
                    stroke="#4f46e5"
                    fill="#e0e7ff"
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>
      </div>

      {/* Champion Model Snapshot */}
      {championModels.length > 0 && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
            <h3 className="text-sm font-semibold text-slate-900">Active Champion Models</h3>
            <Link to="/monitoring" className="text-xs font-medium text-indigo-600 hover:underline">
              Open Model Monitoring →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-2.5">Task</th>
                  <th className="px-5 py-2.5">Champion Model</th>
                  <th className="px-5 py-2.5">Metric</th>
                  <th className="px-5 py-2.5">Score</th>
                  <th className="px-5 py-2.5">Dataset Version</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {championModels.map((m) => (
                  <tr key={m.task_key}>
                    <td className="px-5 py-3 font-medium text-slate-900">{m.display_name}</td>
                    <td className="px-5 py-3 font-mono text-indigo-700">{m.champion_model}</td>
                    <td className="px-5 py-3 font-mono text-slate-600">{m.selection_metric}</td>
                    <td className="px-5 py-3 font-semibold tabular-nums">{m.champion_score}</td>
                    <td className="px-5 py-3 font-mono text-slate-500">{m.dataset.version}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
};
