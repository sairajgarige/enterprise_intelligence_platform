import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertOctagon,
  ArrowUpRight,
  Bot,
  Building2,
  Cpu,
  FileText,
  IndianRupee,
  MessageSquareText,
  RefreshCw,
  Server,
  ShieldCheck,
  Sparkles,
  Users,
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
import { fetchDemoOverview, type DemoOverviewResponse } from "../api/demo";
import { MetricCard } from "./MetricCard";
import { StatusBadge } from "./StatusBadge";
import { Button, ChartCard, EmptyState } from "./ui";
import { useAuth } from "../context/AuthContext";
import {
  CHART_COLORS,
  DARK_AXIS_LINE,
  DARK_AXIS_TICK,
  DARK_TOOLTIP_STYLE,
  SENTIMENT_CHART_COLORS,
} from "../lib/chartTheme";
import type { ModelCatalogResponse } from "../types/ml";

function formatCr(inr: number): string {
  return `₹${(inr / 1e7).toFixed(2)} Cr`;
}

function formatLakh(inr: number): string {
  return `₹${(inr / 1e5).toFixed(1)}L`;
}

const ROLE_PROMPTS: Record<string, string[]> = {
  org_admin: [
    "Which product generated the highest revenue?",
    "What is our annual leave policy?",
    "Which servers have unusual CPU usage?",
  ],
  business_manager: [
    "Which product generated the highest revenue?",
    "Summarize our FY 2026 financial margin and budget variance.",
    "What are the key pillars in Business Strategy 2026?",
  ],
  hr_manager: [
    "What is our annual leave policy?",
    "How many Earned Leave days can be carried forward?",
    "Summarize our structured interview process in Recruitment Policy.",
  ],
  data_analyst: [
    "Which product generated the highest revenue?",
    "What are the most common customer complaints?",
    "Which servers have unusual CPU usage?",
  ],
  support_manager: [
    "What are the most common customer complaints?",
    "What actions are recommended in the Customer Feedback Report?",
  ],
  it_ops_manager: [
    "Which servers have unusual CPU usage?",
    "What caused the critical incident on srv-hyd-db-01?",
  ],
  employee: [
    "What is our annual leave policy?",
    "What is the hybrid working schedule in the Employee Handbook?",
    "What annual learning budget do employees receive?",
  ],
};

export const NexoraRoleDashboard: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<DemoOverviewResponse | null>(null);
  const [mlCatalog, setMlCatalog] = useState<ModelCatalogResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, mlRes] = await Promise.allSettled([
        fetchDemoOverview(),
        apiClient.get<ModelCatalogResponse>("/ml/models"),
      ]);
      if (ov.status === "fulfilled") {
        setData(ov.value);
      } else {
        setError("Failed to load Nexora demo dashboard.");
      }
      if (mlRes.status === "fulfilled") {
        setMlCatalog(mlRes.value.data);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const role = user?.role ?? "employee";
  const prompts = ROLE_PROMPTS[role] ?? ROLE_PROMPTS.employee;
  const championModels = Object.values(mlCatalog?.models ?? {});

  return (
    <div className="space-y-6">
      {/* Role-aware Nexora Hero */}
      <section className="relative overflow-hidden rounded-2xl border border-line bg-surface-card p-6 sm:p-7">
        <div
          className="pointer-events-none absolute inset-0 eip-subtle-grid opacity-45"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-violet-600/15 blur-3xl"
          aria-hidden="true"
        />
        <div className="relative flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[10.5px] font-semibold uppercase tracking-wider text-amber-300">
                DEMO DATA
              </span>
              <span className="inline-flex items-center gap-1.5 text-xs text-ink-muted">
                <Building2 className="h-3.5 w-3.5" />
                Nexora Technologies Pvt. Ltd. • Hyderabad, India • 50 Employees
              </span>
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-ink-primary sm:text-3xl">
              {user?.role_label} Workspace
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-ink-secondary">
              Signed in as <strong className="text-ink-primary">{user?.full_name}</strong>.
              Showing only datasets and documents authorized for your role via backend RBAC.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/assistant"
              className="inline-flex items-center gap-2 rounded-lg bg-violet-600 px-3.5 py-2 text-sm font-medium text-white transition hover:bg-violet-500"
            >
              <Sparkles className="h-4 w-4" />
              Ask AI Assistant
            </Link>
            <Button
              variant="secondary"
              loading={loading}
              onClick={() => void load()}
              icon={<RefreshCw className="h-3.5 w-3.5" />}
            >
              Refresh
            </Button>
          </div>
        </div>
      </section>

      {error && <div className="eip-alert-error">{error}</div>}

      {/* Top KPI Strip tailored to role permissions */}
      {data && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCard
            title="Authorized Documents"
            value={String(data.authorized_document_count)}
            subtitle={
              data.total_org_document_count
                ? `of ${data.total_org_document_count} total demo documents`
                : "RBAC-filtered for your role"
            }
            icon={FileText}
            accent="violet"
          />

          {data.sales && (
            <MetricCard
              title="FY 2026 Revenue"
              value={formatCr(data.sales.total_revenue_inr)}
              subtitle={`Top: ${data.sales.top_product}`}
              icon={IndianRupee}
              accent="emerald"
            />
          )}

          {data.hr && (
            <MetricCard
              title="Total Employees"
              value={String(data.hr.total_employees)}
              subtitle={`Avg attendance ${data.hr.avg_attendance_pct}% • Perf ${data.hr.avg_performance_score}/5`}
              icon={Users}
              accent="cyan"
            />
          )}

          {data.support && (
            <MetricCard
              title="Support Tickets"
              value={String(data.support.total_tickets)}
              subtitle={`${data.support.high_priority_count} high-priority • ${data.support.avg_resolution_hours}h avg`}
              icon={MessageSquareText}
              accent="amber"
            />
          )}

          {data.it_ops && (
            <MetricCard
              title="Open CPU Anomalies"
              value={String(data.it_ops.open_anomaly_count)}
              subtitle={`${data.it_ops.server_count} monitored servers • ${data.it_ops.total_errors} errors`}
              icon={AlertOctagon}
              accent={data.it_ops.open_anomaly_count > 0 ? "coral" : "emerald"}
            />
          )}

          {role === "data_analyst" && (
            <MetricCard
              title="ML Champion Models"
              value={String(championModels.length)}
              subtitle="MLflow-tracked public models"
              icon={Cpu}
              accent="violet"
            />
          )}

          {role === "employee" && (
            <>
              <MetricCard
                title="Annual Earned Leave"
                value="18 days"
                subtitle="Plus 6 casual & 10 sick days"
                icon={ShieldCheck}
                accent="emerald"
              />
              <MetricCard
                title="Hybrid Model"
                value="3 / 2"
                subtitle="Days office / remote per week"
                icon={Building2}
                accent="cyan"
              />
              <MetricCard
                title="L&D Stipend"
                value="₹40,000"
                subtitle="Annual learning allowance"
                icon={Sparkles}
                accent="violet"
              />
            </>
          )}
        </div>
      )}

      {/* SALES & REVENUE SECTION (Admin, Business Manager, Data Analyst) */}
      {data?.sales && (
        <div className="grid gap-5 lg:grid-cols-12">
          <ChartCard
            title="Monthly Revenue Trend (FY 2026)"
            subtitle={`${data.sales.transaction_count} transactions • ${data.sales.total_units_sold.toLocaleString()} units sold (DEMO DATA)`}
            className="lg:col-span-7"
          >
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.sales.monthly_trends}>
                  <defs>
                    <linearGradient id="nxRevGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={CHART_COLORS.violet} stopOpacity={0.35} />
                      <stop offset="100%" stopColor={CHART_COLORS.violet} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                  <XAxis dataKey="month" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis tickFormatter={(v) => `₹${(v / 1e5).toFixed(0)}L`} tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                  <Tooltip
                    {...DARK_TOOLTIP_STYLE}
                    formatter={(value: number) => [formatLakh(value), "Revenue"]}
                  />
                  <Area type="monotone" dataKey="revenue_inr" stroke={CHART_COLORS.violet} strokeWidth={2} fill="url(#nxRevGrad)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>

          <ChartCard
            title="Product Performance"
            subtitle={`Leader: ${data.sales.top_product}`}
            className="lg:col-span-5"
          >
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.sales.by_product} layout="vertical" margin={{ left: 10, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
                  <XAxis type="number" tickFormatter={(v) => `₹${(v / 1e7).toFixed(1)}Cr`} tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis type="category" dataKey="product" width={128} tick={{ fill: "#A1A1AA", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    {...DARK_TOOLTIP_STYLE}
                    formatter={(value: number) => [formatCr(value), "Revenue"]}
                  />
                  <Bar dataKey="revenue_inr" fill={CHART_COLORS.cyan} radius={[0, 6, 6, 0]} barSize={18} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      )}

      {/* FINANCE BUDGET TABLE (Admin, Business Manager ONLY) */}
      {data?.finance && (
        <section className="eip-panel overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-3.5">
            <div>
              <h3 className="text-sm font-semibold text-ink-primary">FY 2026 Budget vs Actual Spend</h3>
              <p className="text-xs text-ink-muted">
                Restricted Finance dataset • Allocated {formatCr(data.finance.total_allocated_inr)} vs Actual {formatCr(data.finance.total_actual_inr)}
              </p>
            </div>
            <span className="rounded-md border border-violet-500/25 bg-violet-500/10 px-2 py-0.5 text-[10.5px] font-medium text-violet-300">
              Restricted Access
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line-subtle text-xs">
              <thead className="eip-table-head">
                <tr>
                  <th className="px-5 py-2.5">Department</th>
                  <th className="px-5 py-2.5 text-right">Allocated</th>
                  <th className="px-5 py-2.5 text-right">Actual</th>
                  <th className="px-5 py-2.5 text-right">Utilization</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {data.finance.departments.map((d) => (
                  <tr key={d.department} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-3 font-medium text-ink-primary">{d.department}</td>
                    <td className="px-5 py-3 text-right font-mono text-ink-secondary tabular-nums">{formatLakh(d.allocated_budget_inr)}</td>
                    <td className="px-5 py-3 text-right font-mono text-ink-primary tabular-nums">{formatLakh(d.actual_spend_inr)}</td>
                    <td className="px-5 py-3 text-right">
                      <span className={`font-mono font-semibold ${d.utilization_pct > 100 ? "text-rose-300" : "text-emerald-300"}`}>
                        {d.utilization_pct}%
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* HR SECTION (Admin + HR Manager) */}
      {data?.hr && (
        <div className="grid gap-5 lg:grid-cols-12">
          <ChartCard
            title="Workforce Distribution by Department"
            subtitle={`${data.hr.total_employees} employees • Hyderabad HQ (DEMO DATA)`}
            className="lg:col-span-5"
          >
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.hr.departments}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                  <XAxis dataKey="department" tick={{ fill: "#A1A1AA", fontSize: 10.5 }} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis allowDecimals={false} tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                  <Bar dataKey="headcount" name="Employees" fill={CHART_COLORS.violet} radius={[6, 6, 0, 0]} barSize={28} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>

          <section className="eip-panel overflow-hidden lg:col-span-7">
            <div className="border-b border-line px-5 py-3.5">
              <h3 className="text-sm font-semibold text-ink-primary">Department Attendance &amp; Performance</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line-subtle text-xs">
                <thead className="eip-table-head">
                  <tr>
                    <th className="px-5 py-2.5">Department</th>
                    <th className="px-5 py-2.5 text-right">Headcount</th>
                    <th className="px-5 py-2.5 text-right">Avg Attendance</th>
                    <th className="px-5 py-2.5 text-right">Avg Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {data.hr.departments.map((d) => (
                    <tr key={d.department} className="hover:bg-white/[0.02]">
                      <td className="px-5 py-3 font-medium text-ink-primary">{d.department}</td>
                      <td className="px-5 py-3 text-right font-mono text-ink-secondary tabular-nums">{d.headcount}</td>
                      <td className="px-5 py-3 text-right font-mono text-emerald-300 tabular-nums">{d.avg_attendance_pct}%</td>
                      <td className="px-5 py-3 text-right font-mono text-ink-primary tabular-nums">{d.avg_performance_score} / 5</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {/* CUSTOMER SUPPORT SECTION (Admin, Support Manager, Data Analyst, Business Manager) */}
      {data?.support && (
        <div className="grid gap-5 lg:grid-cols-12">
          <ChartCard
            title="Customer Sentiment"
            subtitle="80 preloaded tickets analyzed"
            className="lg:col-span-4"
          >
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data.support.sentiment_distribution} dataKey="value" nameKey="name" innerRadius={46} outerRadius={74} paddingAngle={3} stroke="none">
                    {data.support.sentiment_distribution.map((s) => (
                      <Cell key={s.name} fill={SENTIMENT_CHART_COLORS[s.name] ?? CHART_COLORS.violet} />
                    ))}
                  </Pie>
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>

          <ChartCard
            title="Most Common Complaint Categories"
            subtitle="Linked directly to Customer Intelligence NLP module"
            className="lg:col-span-8"
            action={
              <Link to="/customer-intelligence" className="text-xs font-medium text-violet-400 hover:text-violet-300">
                Open Tickets →
              </Link>
            }
          >
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.support.category_distribution} layout="vertical" margin={{ left: 10, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis type="category" dataKey="name" width={132} tick={{ fill: "#A1A1AA", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                  <Bar dataKey="value" name="Tickets" fill={CHART_COLORS.coral} radius={[0, 6, 6, 0]} barSize={16} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      )}

      {/* IT OPERATIONS SECTION (Admin, IT Ops Manager, Data Analyst) */}
      {data?.it_ops && (
        <div className="grid gap-5 lg:grid-cols-12">
          <ChartCard
            title="Server Peak vs Average CPU (%)"
            subtitle="Anomalies detected on srv-hyd-db-01 and srv-hyd-ai-01"
            className="lg:col-span-6"
            action={
              <Link to="/anomalies" className="text-xs font-medium text-violet-400 hover:text-violet-300">
                Anomaly Monitor →
              </Link>
            }
          >
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.it_ops.servers}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                  <XAxis dataKey="server_id" tick={{ fill: "#A1A1AA", fontSize: 10 }} axisLine={DARK_AXIS_LINE} tickLine={false} />
                  <YAxis unit="%" tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                  <Bar dataKey="avg_cpu_pct" name="Avg CPU %" fill={CHART_COLORS.cyan} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="peak_cpu_pct" name="Peak CPU %" fill={CHART_COLORS.coral} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>

          <section className="eip-panel overflow-hidden lg:col-span-6">
            <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
              <div className="flex items-center gap-2">
                <Server className="h-4 w-4 text-rose-400" />
                <h3 className="text-sm font-semibold text-ink-primary">
                  Open Anomaly Alerts ({data.it_ops.open_alerts.length})
                </h3>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line-subtle text-xs">
                <thead className="eip-table-head">
                  <tr>
                    <th className="px-4 py-2.5">Metric</th>
                    <th className="px-4 py-2.5 text-right">Observed / Base</th>
                    <th className="px-4 py-2.5">Severity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {data.it_ops.open_alerts.length === 0 ? (
                    <tr>
                      <td colSpan={3} className="p-6">
                        <EmptyState compact title="No open CPU anomalies" />
                      </td>
                    </tr>
                  ) : (
                    data.it_ops.open_alerts.map((a) => (
                      <tr key={a.id} className="hover:bg-white/[0.02]">
                        <td className="px-4 py-3 font-mono text-violet-300">{a.metric_name}</td>
                        <td className="px-4 py-3 text-right font-mono text-ink-primary tabular-nums">
                          {a.observed_value}% / {a.expected_baseline}%
                        </td>
                        <td className="px-4 py-3">
                          <StatusBadge status={a.severity} />
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {/* Bottom Row: Suggested Role Prompts + Authorized Documents */}
      <div className="grid gap-5 lg:grid-cols-12">
        <section className="eip-panel p-5 lg:col-span-5">
          <div className="mb-3 flex items-center gap-2">
            <Bot className="h-4 w-4 text-violet-400" />
            <h3 className="text-sm font-semibold text-ink-primary">
              Try RAG Assistant Questions
            </h3>
          </div>
          <p className="mb-4 text-xs text-ink-muted">
            Answers use real preloaded Nexora documents with verified citations restricted to your role.
          </p>
          <div className="space-y-2">
            {prompts.map((q) => (
              <Link
                key={q}
                to="/assistant"
                className="group flex items-center justify-between gap-3 rounded-xl border border-line bg-surface-secondary/70 px-3.5 py-2.5 text-xs text-ink-primary transition hover:border-violet-500/35 hover:bg-surface-elevated"
              >
                <span>&ldquo;{q}&rdquo;</span>
                <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-ink-muted group-hover:text-violet-300" />
              </Link>
            ))}
          </div>
        </section>

        <section className="eip-panel overflow-hidden lg:col-span-7">
          <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
            <h3 className="text-sm font-semibold text-ink-primary">
              Your Authorized Documents ({data?.authorized_document_count ?? 0})
            </h3>
            <Link to="/documents" className="text-xs font-medium text-violet-400 hover:text-violet-300">
              Open Library →
            </Link>
          </div>
          <div className="max-h-72 overflow-y-auto">
            <table className="min-w-full divide-y divide-line-subtle text-xs">
              <thead className="eip-table-head sticky top-0">
                <tr>
                  <th className="px-5 py-2.5">Title</th>
                  <th className="px-5 py-2.5">Department</th>
                  <th className="px-5 py-2.5 text-right">Chunks</th>
                  <th className="px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {(data?.authorized_documents ?? []).map((doc) => (
                  <tr key={doc.id} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-2.5">
                      <p className="font-medium text-ink-primary">{doc.title}</p>
                      <p className="font-mono text-[10px] text-ink-muted">{doc.filename}</p>
                    </td>
                    <td className="px-5 py-2.5 text-ink-secondary">{doc.department}</td>
                    <td className="px-5 py-2.5 text-right font-mono text-ink-muted tabular-nums">
                      {doc.chunk_count}
                    </td>
                    <td className="px-5 py-2.5">
                      <StatusBadge status={doc.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
};
