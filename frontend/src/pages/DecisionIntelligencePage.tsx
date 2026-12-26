import React, { useEffect, useState } from "react";
import { Compass, Microscope, Scale } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "../api/client";
import { Button, ChartCard, PageHeader, Tabs } from "../components/ui";
import {
  CHART_COLORS,
  DARK_AXIS_LINE,
  DARK_AXIS_TICK,
  DARK_TOOLTIP_STYLE,
} from "../lib/chartTheme";

type TabId = "decision" | "rca";

interface KPIs {
  documents: number;
  tickets: number;
  high_priority_tickets: number;
  open_anomalies: number;
  predictions: number;
  workflows: number;
}

interface ScenarioRow {
  scenario: string;
  description: string;
  allocation: Record<string, number>;
  total_staff: number;
  monthly_cost_usd: number;
  payment_utilization_pct: number;
  payment_estimated_backlog: number;
  within_budget: boolean;
  meets_payment_sla_target: boolean;
}

interface StaffingResult {
  question: string;
  verdict: string;
  rationale: string;
  recommended_payment_staff: number;
  current_payment_staff: number;
  recommended_delta: number;
  lp_feasible: boolean;
  lp_note: string;
  forecast_summary: {
    source_model: string;
    dataset: string;
    total_forecast_tickets: number;
    demand_by_team: Record<string, number>;
  };
  assumptions: Record<string, unknown>;
  scenarios: ScenarioRow[];
}

interface RCAReport {
  problem_description: string;
  observed_evidence: string[];
  potential_contributing_factors: Array<{
    factor: string;
    evidence_type: string;
    finding: string;
    causal_status: string;
  }>;
  evidence_hierarchy: Record<string, string>;
  supporting_data: {
    dataset: string;
    correlations: Array<{
      feature: string;
      pearson_r: number;
      pearson_p: number;
      significant_at_0_05: boolean;
    }>;
    hypothesis_tests: Array<{
      feature: string;
      delayed_mean: number;
      on_target_mean: number;
      welch_t: number;
      welch_p: number;
    }>;
    shap_feature_importance: Array<{ feature: string; importance: number }>;
  };
  additional_investigation_requirements: string[];
}

export const DecisionIntelligencePage: React.FC<{ defaultTab?: TabId }> = ({
  defaultTab = "decision",
}) => {
  const [tab, setTab] = useState<TabId>(defaultTab);

  useEffect(() => {
    setTab(defaultTab);
  }, [defaultTab]);

  const [kpis, setKpis] = useState<KPIs | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [currentPayStaff, setCurrentPayStaff] = useState(12);
  const [paymentShare, setPaymentShare] = useState(18);
  const [ticketsPerDay, setTicketsPerDay] = useState(120);
  const [costPerAgent, setCostPerAgent] = useState(5500);
  const [budgetCeiling, setBudgetCeiling] = useState(950000);
  const [staffingResult, setStaffingResult] = useState<StaffingResult | null>(null);

  const [problem, setProblem] = useState(
    "Investigate rising operational delivery delays and high-priority payment complaints."
  );
  const [rcaReport, setRcaReport] = useState<RCAReport | null>(null);

  useEffect(() => {
    apiClient
      .get<KPIs>("/decision/kpis")
      .then((r) => setKpis(r.data))
      .catch(() => {});
  }, []);

  const handleOptimize = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { data } = await apiClient.post<StaffingResult>("/decision/staffing-optimize", {
        payment_share_pct: paymentShare,
        technical_share_pct: 47,
        tickets_per_agent_per_day: ticketsPerDay,
        working_days_per_month: 22,
        monthly_cost_per_agent_usd: costPerAgent,
        budget_ceiling_usd: budgetCeiling,
        current_payment_staff: currentPayStaff,
        target_sla_utilization: 0.85,
        forecast_horizon_days: 30,
      });
      setStaffingResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Optimization failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleRunRca = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const { data } = await apiClient.post<RCAReport>("/decision/rca", {
        problem_statement: problem,
        include_documents: true,
      });
      setRcaReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "RCA investigation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Intelligence • Causal & Optimization Engine"
        title={tab === "rca" ? "Root Cause Analysis" : "Decision Intelligence"}
        description="Statistical hypothesis testing, causal evidence hierarchy, forecast-driven HiGHS Linear Programming, and scenario comparison."
      />

      {kpis && (
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {[
            { label: "Documents", val: kpis.documents },
            { label: "Tickets", val: kpis.tickets },
            { label: "High-Prio", val: kpis.high_priority_tickets },
            { label: "Open Alerts", val: kpis.open_anomalies },
            { label: "Predictions", val: kpis.predictions },
            { label: "Workflows", val: kpis.workflows },
          ].map((item) => (
            <div
              key={item.label}
              className="eip-panel px-4 py-3"
            >
              <p className="text-[11px] font-medium text-ink-muted">{item.label}</p>
              <p className="mt-1 text-2xl font-semibold text-ink-primary tabular-nums">
                {item.val}
              </p>
            </div>
          ))}
        </div>
      )}

      {error && <div className="eip-alert-error">{error}</div>}

      <Tabs<TabId>
        value={tab}
        onChange={setTab}
        options={[
          { id: "decision", label: "Staffing Optimizer (LP)", icon: Scale },
          { id: "rca", label: "Root Cause Investigation", icon: Microscope },
        ]}
      />

      {tab === "decision" && (
        <div className="space-y-5">
          <section className="eip-panel p-6">
            <div className="mb-4 flex items-center gap-2">
              <Compass className="h-4 w-4 text-violet-400" />
              <h3 className="text-sm font-semibold text-ink-primary">
                Should we allocate more support employees to Payment Support next month?
              </h3>
            </div>
            <form onSubmit={handleOptimize} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
              <div>
                <label className="eip-label mb-1.5">Current Payment Staff</label>
                <input
                  type="number"
                  min={1}
                  value={currentPayStaff}
                  onChange={(e) => setCurrentPayStaff(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
              <div>
                <label className="eip-label mb-1.5">Payment Share (%)</label>
                <input
                  type="number"
                  min={1}
                  max={80}
                  value={paymentShare}
                  onChange={(e) => setPaymentShare(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
              <div>
                <label className="eip-label mb-1.5">Tickets / Agent / Day</label>
                <input
                  type="number"
                  min={5}
                  value={ticketsPerDay}
                  onChange={(e) => setTicketsPerDay(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
              <div>
                <label className="eip-label mb-1.5">Cost / Agent / Mo ($)</label>
                <input
                  type="number"
                  min={500}
                  value={costPerAgent}
                  onChange={(e) => setCostPerAgent(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
              <div>
                <label className="eip-label mb-1.5">Budget Ceiling ($)</label>
                <input
                  type="number"
                  min={10000}
                  value={budgetCeiling}
                  onChange={(e) => setBudgetCeiling(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
              <div className="flex items-end">
                <Button type="submit" variant="primary" loading={loading} className="w-full">
                  {loading ? "Solving LP…" : "Optimize"}
                </Button>
              </div>
            </form>
          </section>

          {staffingResult && (
            <>
              <div className="rounded-xl border border-violet-500/30 bg-violet-500/[0.08] p-5">
                <p className="font-mono text-[10.5px] font-semibold uppercase tracking-wider text-violet-300">
                  Recommendation • {staffingResult.forecast_summary.source_model}
                </p>
                <h4 className="mt-1.5 text-lg font-semibold text-ink-primary">
                  {staffingResult.verdict}
                </h4>
                <p className="mt-1.5 text-sm leading-relaxed text-ink-secondary">
                  {staffingResult.rationale}
                </p>
                <p className="mt-2 font-mono text-[11px] text-ink-muted">{staffingResult.lp_note}</p>
              </div>

              <div className="grid gap-5 lg:grid-cols-2">
                <section className="eip-panel overflow-hidden">
                  <div className="border-b border-line px-5 py-3.5">
                    <h3 className="text-sm font-semibold text-ink-primary">Scenario Comparison</h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-line-subtle text-xs">
                      <thead className="eip-table-head">
                        <tr>
                          <th className="px-4 py-2.5">Scenario</th>
                          <th className="px-4 py-2.5">Pay Staff</th>
                          <th className="px-4 py-2.5">Cost ($)</th>
                          <th className="px-4 py-2.5">Util %</th>
                          <th className="px-4 py-2.5">SLA</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-line-subtle">
                        {staffingResult.scenarios.map((sc) => (
                          <tr key={sc.scenario} className="hover:bg-white/[0.02]">
                            <td className="px-4 py-3 font-mono font-medium text-violet-300">
                              {sc.scenario}
                            </td>
                            <td className="px-4 py-3 font-mono text-ink-primary tabular-nums">
                              {sc.allocation.payment_support}
                            </td>
                            <td className="px-4 py-3 font-mono text-ink-secondary tabular-nums">
                              ${sc.monthly_cost_usd.toLocaleString()}
                            </td>
                            <td className="px-4 py-3 font-mono text-ink-primary tabular-nums">
                              {sc.payment_utilization_pct}%
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10.5px] font-medium ring-1 ring-inset ${
                                  sc.meets_payment_sla_target
                                    ? "bg-emerald-500/12 text-emerald-300 ring-emerald-500/25"
                                    : "bg-rose-500/12 text-rose-300 ring-rose-500/25"
                                }`}
                              >
                                {sc.meets_payment_sla_target ? "Meets SLA" : "At Risk"}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>

                <ChartCard
                  title="Payment Team Utilization by Scenario"
                  subtitle="Target SLA threshold: 85% utilization"
                >
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={staffingResult.scenarios}>
                        <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                        <XAxis dataKey="scenario" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                        <YAxis tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} unit="%" />
                        <Tooltip {...DARK_TOOLTIP_STYLE} />
                        <Legend wrapperStyle={{ fontSize: "11px" }} />
                        <Bar
                          dataKey="payment_utilization_pct"
                          name="Payment Util %"
                          fill={CHART_COLORS.violet}
                          radius={[6, 6, 0, 0]}
                          barSize={32}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>
            </>
          )}
        </div>
      )}

      {tab === "rca" && (
        <div className="space-y-5">
          <section className="eip-panel p-5">
            <form onSubmit={handleRunRca} className="flex flex-wrap gap-2.5">
              <input
                type="text"
                value={problem}
                onChange={(e) => setProblem(e.target.value)}
                className="eip-input min-w-[260px] flex-1"
              />
              <Button
                type="submit"
                variant="primary"
                loading={loading}
                icon={<Microscope className="h-3.5 w-3.5" />}
              >
                {loading ? "Investigating…" : "Run Root Cause Analysis"}
              </Button>
            </form>
          </section>

          {rcaReport && (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {Object.entries(rcaReport.evidence_hierarchy).map(([k, v]) => {
                  const isCausal = k === "causal_evidence";
                  return (
                    <div
                      key={k}
                      className={`rounded-xl border p-4 text-xs ${
                        isCausal
                          ? "border-amber-500/30 bg-amber-500/[0.07] text-amber-100"
                          : "border-line bg-surface-card text-ink-secondary"
                      }`}
                    >
                      <p
                        className={`font-semibold uppercase tracking-wider ${
                          isCausal ? "text-amber-300" : "text-violet-300"
                        }`}
                      >
                        {k.replace("_", " ")}
                      </p>
                      <p className="mt-1.5 leading-relaxed">{v}</p>
                    </div>
                  );
                })}
              </div>

              <div className="grid gap-5 lg:grid-cols-2">
                <section className="eip-panel overflow-hidden">
                  <div className="border-b border-line px-5 py-3.5">
                    <h3 className="text-sm font-semibold text-ink-primary">
                      Statistical Hypothesis Tests (Delayed vs On-Target)
                    </h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-line-subtle text-xs">
                      <thead className="eip-table-head">
                        <tr>
                          <th className="px-4 py-2.5">Feature</th>
                          <th className="px-4 py-2.5">Delayed</th>
                          <th className="px-4 py-2.5">On-Target</th>
                          <th className="px-4 py-2.5 text-right">Welch p</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-line-subtle">
                        {rcaReport.supporting_data.hypothesis_tests.slice(0, 7).map((h) => (
                          <tr key={h.feature} className="hover:bg-white/[0.02]">
                            <td className="px-4 py-2.5 font-mono text-violet-300">{h.feature}</td>
                            <td className="px-4 py-2.5 font-mono text-ink-secondary tabular-nums">
                              {h.delayed_mean}
                            </td>
                            <td className="px-4 py-2.5 font-mono text-ink-secondary tabular-nums">
                              {h.on_target_mean}
                            </td>
                            <td className="px-4 py-2.5 text-right font-mono text-ink-primary tabular-nums">
                              {h.welch_p}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>

                <section className="eip-panel p-5">
                  <h3 className="text-sm font-semibold text-ink-primary">
                    Observed Evidence &amp; Next Steps
                  </h3>
                  <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-ink-secondary">
                    {rcaReport.observed_evidence.map((e, i) => (
                      <li key={i}>{e}</li>
                    ))}
                  </ul>
                  <h4 className="eip-label mt-5 mb-2">Further Investigation Required</h4>
                  <ul className="list-disc space-y-1 pl-4 text-xs leading-relaxed text-ink-muted">
                    {rcaReport.additional_investigation_requirements.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </section>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
