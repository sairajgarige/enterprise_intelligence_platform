import React, { useCallback, useEffect, useState } from "react";
import { AlertOctagon, RefreshCw, ShieldAlert } from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { Button, ChartCard, EmptyState, PageHeader } from "../components/ui";
import {
  CHART_COLORS,
  DARK_AXIS_LINE,
  DARK_AXIS_TICK,
  DARK_TOOLTIP_STYLE,
} from "../lib/chartTheme";

interface ScoredPoint {
  timestamp: string;
  value: number;
  expected_baseline: number;
  expected_low: number;
  expected_high: number;
  score: number;
  is_anomaly: boolean;
  severity: string;
  anomalyMarker?: number | null;
}

interface BenchmarkSeries {
  dataset_key: string;
  metric_name: string;
  champion_algorithm: string;
  threshold: number;
  series: ScoredPoint[];
}

interface AlgoComparison {
  algorithm: string;
  metrics: {
    threshold: number;
    precision: number;
    recall: number;
    f1_score: number;
    fpr: number;
    detected_windows: number;
    total_windows: number;
    avg_detection_delay_min: number | null;
  };
}

interface CatalogDataset {
  dataset_key: string;
  title: string;
  source_name: string;
  license: string;
  champion_algorithm: string;
  threshold: number;
  comparisons: AlgoComparison[];
  disclaimer: string;
}

interface AlertRecord {
  id: string;
  metric_name: string;
  algorithm: string;
  event_timestamp: string;
  observed_value: number;
  expected_baseline: number;
  anomaly_score: number;
  severity: string;
  status: string;
  supporting_evidence: Record<string, unknown>;
  investigation_notes: Array<{ author_name: string; note: string; created_at: string }>;
}

export const AnomalyPage: React.FC = () => {
  const [catalog, setCatalog] = useState<Record<string, CatalogDataset>>({});
  const [datasetKey, setDatasetKey] = useState("nab_ec2_cpu");
  const [benchmark, setBenchmark] = useState<BenchmarkSeries | null>(null);
  const [alerts, setAlerts] = useState<AlertRecord[]>([]);
  const [severityFilter, setSeverityFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedAlert, setSelectedAlert] = useState<AlertRecord | null>(null);
  const [noteInput, setNoteInput] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setError(null);
    try {
      const [catRes, seriesRes, alertsRes] = await Promise.all([
        apiClient.get<{ datasets: Record<string, CatalogDataset> }>("/anomalies/models"),
        apiClient.get<BenchmarkSeries>(`/anomalies/benchmark/${datasetKey}`, {
          params: { tail: 250 },
        }),
        apiClient.get<AlertRecord[]>("/anomalies/alerts", {
          params: {
            severity: severityFilter || undefined,
            status: statusFilter || undefined,
          },
        }),
      ]);
      setCatalog(catRes.data.datasets);
      setBenchmark(seriesRes.data);
      setAlerts(alertsRes.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load anomaly data.");
    }
  }, [datasetKey, severityFilter, statusFilter]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleUpdateAlert = async (alertId: string, status?: string, note?: string) => {
    try {
      const { data } = await apiClient.patch<AlertRecord>(`/anomalies/alerts/${alertId}`, {
        ...(status ? { status } : {}),
        ...(note ? { note } : {}),
      });
      setSelectedAlert(data);
      setNoteInput("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update alert.");
    }
  };

  const chartData = (benchmark?.series ?? []).map((p) => ({
    ...p,
    timeLabel: p.timestamp.slice(5, 16).replace("T", " "),
    anomalyMarker: p.is_anomaly ? p.value : null,
  }));

  const activeCatalog = catalog[datasetKey];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Intelligence • Operations Monitoring"
        title="Anomaly Detection"
        description="Statistical and ML anomaly monitoring benchmarked on Numenta Anomaly Benchmark (NAB) AWS CloudWatch telemetry."
        actions={
          <Button
            variant="secondary"
            onClick={() => void loadAll()}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
        }
      />

      <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/25 bg-amber-500/[0.06] px-4 py-3 text-xs text-amber-200">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
        <span>
          <strong className="text-amber-100">Interpretation Notice:</strong> Detected anomalies
          indicate statistically unusual operational patterns relative to historical baselines —
          they are <strong>not</strong> confirmed fraud, outages, or security attacks without human
          investigation.
        </span>
      </div>

      {error && <div className="eip-alert-error">{error}</div>}

      <ChartCard
        title={activeCatalog?.title ?? "Metric Time Series"}
        subtitle={
          benchmark
            ? `Champion: ${benchmark.champion_algorithm} • Calibrated threshold: ${benchmark.threshold}`
            : undefined
        }
        action={
          <select
            value={datasetKey}
            onChange={(e) => setDatasetKey(e.target.value)}
            className="eip-select py-1.5 text-xs"
          >
            <option value="nab_ec2_cpu">AWS EC2 CPU Utilization (NAB)</option>
            <option value="nab_rds_cpu">AWS RDS CPU Utilization (NAB)</option>
          </select>
        }
      >
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
              <XAxis dataKey="timeLabel" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} minTickGap={32} />
              <YAxis tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
              <Tooltip {...DARK_TOOLTIP_STYLE} />
              <Legend wrapperStyle={{ fontSize: "11px" }} />
              <Area
                type="monotone"
                dataKey="expected_high"
                name="Expected Upper"
                stroke="none"
                fill={CHART_COLORS.cyan}
                fillOpacity={0.09}
              />
              <Line
                type="monotone"
                dataKey="expected_baseline"
                name="Baseline"
                stroke={CHART_COLORS.slate}
                strokeDasharray="4 4"
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="value"
                name="Observed"
                stroke="#E4E4E7"
                strokeWidth={1.7}
                dot={false}
              />
              <Scatter dataKey="anomalyMarker" name="Flagged Anomaly" fill={CHART_COLORS.coral} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {activeCatalog && (
        <section className="eip-panel overflow-hidden">
          <div className="border-b border-line px-5 py-3.5">
            <h3 className="text-sm font-semibold text-ink-primary">
              Algorithm Comparison ({activeCatalog.dataset_key})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line-subtle text-xs">
              <thead className="eip-table-head">
                <tr>
                  <th className="px-5 py-2.5">Algorithm</th>
                  <th className="px-5 py-2.5">Precision</th>
                  <th className="px-5 py-2.5">Recall</th>
                  <th className="px-5 py-2.5">F1</th>
                  <th className="px-5 py-2.5">FPR</th>
                  <th className="px-5 py-2.5">Windows</th>
                  <th className="px-5 py-2.5 text-right">Avg Delay (min)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {activeCatalog.comparisons.map((row) => (
                  <tr key={row.algorithm} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-3 font-mono font-medium text-violet-300">
                      {row.algorithm}
                    </td>
                    <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.precision}</td>
                    <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.recall}</td>
                    <td className="px-5 py-3 font-mono font-semibold text-ink-primary tabular-nums">
                      {row.metrics.f1_score}
                    </td>
                    <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.fpr}</td>
                    <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">
                      {row.metrics.detected_windows}/{row.metrics.total_windows}
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-ink-muted tabular-nums">
                      {row.metrics.avg_detection_delay_min ?? "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="eip-panel overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
          <div className="flex items-center gap-2">
            <AlertOctagon className="h-4 w-4 text-rose-400" />
            <h3 className="text-sm font-semibold text-ink-primary">
              Organization Alerts ({alerts.length})
            </h3>
          </div>
          <div className="flex gap-2">
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="eip-select py-1.5 text-xs"
            >
              <option value="">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="eip-select py-1.5 text-xs"
            >
              <option value="">All Statuses</option>
              <option value="open">Open</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="investigating">Investigating</option>
              <option value="resolved">Resolved</option>
              <option value="false_positive">False Positive</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line-subtle text-xs">
            <thead className="eip-table-head">
              <tr>
                <th className="px-5 py-2.5">Metric</th>
                <th className="px-5 py-2.5">Observed / Baseline</th>
                <th className="px-5 py-2.5">Score</th>
                <th className="px-5 py-2.5">Severity</th>
                <th className="px-5 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line-subtle">
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-8">
                    <EmptyState
                      compact
                      icon={AlertOctagon}
                      title="No organization alerts recorded"
                      description="Submit a metric series via POST /api/v1/anomalies/detect to generate tracked alerts."
                    />
                  </td>
                </tr>
              ) : (
                alerts.map((a) => (
                  <tr
                    key={a.id}
                    onClick={() => setSelectedAlert(a)}
                    className={`cursor-pointer transition hover:bg-white/[0.03] ${
                      selectedAlert?.id === a.id ? "bg-violet-500/[0.06]" : ""
                    }`}
                  >
                    <td className="px-5 py-3 font-mono font-medium text-ink-primary">{a.metric_name}</td>
                    <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">
                      {a.observed_value} / {a.expected_baseline}
                    </td>
                    <td className="px-5 py-3 font-mono text-ink-primary tabular-nums">{a.anomaly_score}</td>
                    <td className="px-5 py-3">
                      <StatusBadge status={a.severity} />
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={a.status} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {selectedAlert && (
          <div className="border-t border-violet-500/30 bg-surface-elevated p-5 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <strong className="text-sm text-ink-primary">
                Investigation: <span className="font-mono text-violet-300">{selectedAlert.metric_name}</span>{" "}
                <span className="text-ink-muted">(score {selectedAlert.anomaly_score})</span>
              </strong>
              <div className="flex flex-wrap gap-1.5">
                {["acknowledged", "investigating", "resolved", "false_positive"].map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => void handleUpdateAlert(selectedAlert.id, st)}
                    className="rounded-lg border border-line bg-surface-card px-2.5 py-1 text-[11px] font-medium capitalize text-ink-secondary transition hover:border-line-strong hover:text-ink-primary"
                  >
                    {st.replace("_", " ")}
                  </button>
                ))}
              </div>
            </div>
            <div className="mt-3 flex gap-2">
              <input
                type="text"
                value={noteInput}
                onChange={(e) => setNoteInput(e.target.value)}
                placeholder="Add investigation note…"
                className="eip-input flex-1 py-1.5 text-xs"
              />
              <Button
                variant="primary"
                size="sm"
                disabled={!noteInput.trim()}
                onClick={() => void handleUpdateAlert(selectedAlert.id, undefined, noteInput)}
              >
                Add Note
              </Button>
            </div>
            {selectedAlert.investigation_notes.length > 0 && (
              <ul className="mt-3 space-y-1.5 border-t border-line-subtle pt-3 text-ink-secondary">
                {selectedAlert.investigation_notes.map((n, idx) => (
                  <li key={idx}>
                    <strong className="text-ink-primary">{n.author_name}:</strong> {n.note}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </section>
    </div>
  );
};
