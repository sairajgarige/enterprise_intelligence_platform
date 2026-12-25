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

  // Staffing optimizer state
  const [currentPayStaff, setCurrentPayStaff] = useState(12);
  const [paymentShare, setPaymentShare] = useState(18);
  const [ticketsPerDay, setTicketsPerDay] = useState(120);
  const [costPerAgent, setCostPerAgent] = useState(5500);
  const [budgetCeiling, setBudgetCeiling] = useState(950000);
  const [staffingResult, setStaffingResult] = useState<StaffingResult | null>(null);

  // RCA state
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
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          Root Cause Analysis &amp; Decision Intelligence
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Statistical hypothesis testing, causal rigor, forecast-driven HiGHS Linear Programming,
          and scenario comparison.
        </p>
      </div>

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
              className="rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm"
            >
              <p className="text-[11px] font-medium text-slate-500">{item.label}</p>
              <p className="mt-1 text-xl font-semibold text-slate-900 tabular-nums">{item.val}</p>
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="flex gap-2 border-b border-slate-200 pb-2">
        <button
          type="button"
          onClick={() => setTab("decision")}
          className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium ${
            tab === "decision" ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
          }`}
        >
          <Scale className="h-4 w-4" /> Staffing Optimizer (LP)
        </button>
        <button
          type="button"
          onClick={() => setTab("rca")}
          className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium ${
            tab === "rca" ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
          }`}
        >
          <Microscope className="h-4 w-4" /> Root Cause Investigation
        </button>
      </div>

      {tab === "decision" && (
        <div className="space-y-6">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2">
              <Compass className="h-4 w-4 text-indigo-600" />
              <h3 className="text-sm font-semibold text-slate-900">
                Should we allocate more support employees to Payment Support next month?
              </h3>
            </div>
            <form onSubmit={handleOptimize} className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
              <div>
                <label className="block text-[11px] font-medium text-slate-600">
                  Current Payment Staff
                </label>
                <input
                  type="number"
                  min={1}
                  value={currentPayStaff}
                  onChange={(e) => setCurrentPayStaff(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600">
                  Payment Share (%)
                </label>
                <input
                  type="number"
                  min={1}
                  max={80}
                  value={paymentShare}
                  onChange={(e) => setPaymentShare(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600">
                  Tickets / Agent / Day
                </label>
                <input
                  type="number"
                  min={5}
                  value={ticketsPerDay}
                  onChange={(e) => setTicketsPerDay(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600">
                  Cost / Agent / Mo ($)
                </label>
                <input
                  type="number"
                  min={500}
                  value={costPerAgent}
                  onChange={(e) => setCostPerAgent(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600">
                  Budget Ceiling ($)
                </label>
                <input
                  type="number"
                  min={10000}
                  value={budgetCeiling}
                  onChange={(e) => setBudgetCeiling(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div className="flex items-end">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {loading ? "Solving LP…" : "Optimize"}
                </button>
              </div>
            </form>
          </section>

          {staffingResult && (
            <>
              <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-5">
                <p className="text-xs font-semibold uppercase tracking-wider text-indigo-700">
                  Recommendation ({staffingResult.forecast_summary.source_model})
                </p>
                <h4 className="mt-1 text-lg font-semibold text-slate-900">
                  {staffingResult.verdict}
                </h4>
                <p className="mt-1 text-sm text-slate-700">{staffingResult.rationale}</p>
                <p className="mt-2 text-xs text-slate-500">{staffingResult.lp_note}</p>
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <section className="overflow-hidden rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">Scenario Comparison</h3>
                  <div className="mt-3 overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-xs">
                      <thead className="bg-slate-50 text-left uppercase text-slate-500">
                        <tr>
                          <th className="px-3 py-2">Scenario</th>
                          <th className="px-3 py-2">Pay Staff</th>
                          <th className="px-3 py-2">Cost ($)</th>
                          <th className="px-3 py-2">Util %</th>
                          <th className="px-3 py-2">SLA OK</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {staffingResult.scenarios.map((sc) => (
                          <tr key={sc.scenario}>
                            <td className="px-3 py-2.5 font-mono font-medium">{sc.scenario}</td>
                            <td className="px-3 py-2.5 tabular-nums">
                              {sc.allocation.payment_support}
                            </td>
                            <td className="px-3 py-2.5 tabular-nums">
                              ${sc.monthly_cost_usd.toLocaleString()}
                            </td>
                            <td className="px-3 py-2.5 tabular-nums">
                              {sc.payment_utilization_pct}%
                            </td>
                            <td className="px-3 py-2.5">
                              {sc.meets_payment_sla_target ? "Yes" : "Risk"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>

                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Monthly Cost vs Payment Utilization
                  </h3>
                  <div className="mt-3 h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={staffingResult.scenarios}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="scenario" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="payment_utilization_pct" name="Payment Util %" fill="#4f46e5" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>
              </div>
            </>
          )}
        </div>
      )}

      {tab === "rca" && (
        <div className="space-y-6">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <form onSubmit={handleRunRca} className="flex flex-wrap gap-3">
              <input
                type="text"
                value={problem}
                onChange={(e) => setProblem(e.target.value)}
                className="min-w-[260px] flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                disabled={loading}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                {loading ? "Investigating…" : "Run Root Cause Analysis"}
              </button>
            </form>
          </section>

          {rcaReport && (
            <>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {Object.entries(rcaReport.evidence_hierarchy).map(([k, v]) => (
                  <div
                    key={k}
                    className={`rounded-xl border p-4 text-xs ${
                      k === "causal_evidence"
                        ? "border-amber-200 bg-amber-50 text-amber-900"
                        : "border-slate-200 bg-white text-slate-700"
                    }`}
                  >
                    <p className="font-semibold uppercase tracking-wider">{k.replace("_", " ")}</p>
                    <p className="mt-1.5 leading-relaxed">{v}</p>
                  </div>
                ))}
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Statistical Hypothesis Tests (Delayed vs On-Target)
                  </h3>
                  <div className="mt-3 overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-xs">
                      <thead className="bg-slate-50 text-left uppercase text-slate-500">
                        <tr>
                          <th className="px-3 py-2">Feature</th>
                          <th className="px-3 py-2">Delayed</th>
                          <th className="px-3 py-2">On-Target</th>
                          <th className="px-3 py-2">Welch p</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {rcaReport.supporting_data.hypothesis_tests.slice(0, 7).map((h) => (
                          <tr key={h.feature}>
                            <td className="px-3 py-2 font-mono">{h.feature}</td>
                            <td className="px-3 py-2 tabular-nums">{h.delayed_mean}</td>
                            <td className="px-3 py-2 tabular-nums">{h.on_target_mean}</td>
                            <td className="px-3 py-2 tabular-nums">{h.welch_p}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>

                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">Observed Evidence &amp; Next Steps</h3>
                  <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs text-slate-700">
                    {rcaReport.observed_evidence.map((e, i) => (
                      <li key={i}>{e}</li>
                    ))}
                  </ul>
                  <h4 className="mt-4 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Further Investigation Required
                  </h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-600">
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
