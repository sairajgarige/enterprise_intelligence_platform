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
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Anomaly Detection &amp; Alert Monitoring
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Operational metric anomaly detection benchmarked on Numenta Anomaly Benchmark (NAB)
            AWS CloudWatch data.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadAll()}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <span>
          <strong>Interpretation Notice:</strong> Detected anomalies indicate statistically unusual
          operational patterns relative to historical baselines — they are <strong>not</strong>{" "}
          confirmed fraud, outages, or security attacks without human investigation.
        </span>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              {activeCatalog?.title ?? "Metric Time Series"}
            </h3>
            {benchmark && (
              <p className="text-xs text-slate-500">
                Champion: <code>{benchmark.champion_algorithm}</code> • Calibrated threshold:{" "}
                <strong>{benchmark.threshold}</strong>
              </p>
            )}
          </div>
          <select
            value={datasetKey}
            onChange={(e) => setDatasetKey(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="nab_ec2_cpu">AWS EC2 CPU Utilization (NAB)</option>
            <option value="nab_rds_cpu">AWS RDS CPU Utilization (NAB)</option>
          </select>
        </div>

        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="timeLabel" tick={{ fontSize: 10 }} minTickGap={30} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Area
                type="monotone"
                dataKey="expected_high"
                name="Expected Upper"
                stroke="none"
                fill="#e0e7ff"
                fillOpacity={0.5}
              />
              <Line
                type="monotone"
                dataKey="expected_baseline"
                name="Baseline"
                stroke="#64748b"
                strokeDasharray="4 4"
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="value"
                name="Observed"
                stroke="#0f172a"
                strokeWidth={1.8}
                dot={false}
              />
              <Scatter dataKey="anomalyMarker" name="Flagged Anomaly" fill="#e11d48" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </section>

      {activeCatalog && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-6 py-4">
            <h3 className="text-sm font-semibold text-slate-900">
              Algorithm Comparison ({activeCatalog.dataset_key})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Algorithm</th>
                  <th className="px-4 py-2.5">Precision</th>
                  <th className="px-4 py-2.5">Recall</th>
                  <th className="px-4 py-2.5">F1</th>
                  <th className="px-4 py-2.5">FPR</th>
                  <th className="px-4 py-2.5">Windows</th>
                  <th className="px-4 py-2.5">Avg Delay (min)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {activeCatalog.comparisons.map((row) => (
                  <tr key={row.algorithm}>
                    <td className="px-4 py-2.5 font-mono font-medium text-slate-900">
                      {row.algorithm}
                    </td>
                    <td className="px-4 py-2.5 tabular-nums">{row.metrics.precision}</td>
                    <td className="px-4 py-2.5 tabular-nums">{row.metrics.recall}</td>
                    <td className="px-4 py-2.5 tabular-nums font-semibold">{row.metrics.f1_score}</td>
                    <td className="px-4 py-2.5 tabular-nums">{row.metrics.fpr}</td>
                    <td className="px-4 py-2.5 tabular-nums">
                      {row.metrics.detected_windows}/{row.metrics.total_windows}
                    </td>
                    <td className="px-4 py-2.5 tabular-nums">
                      {row.metrics.avg_detection_delay_min ?? "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertOctagon className="h-4 w-4 text-rose-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Organization Alerts ({alerts.length})
            </h3>
          </div>
          <div className="flex gap-2">
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs"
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
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs"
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
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Metric</th>
                <th className="px-4 py-2.5">Observed / Baseline</th>
                <th className="px-4 py-2.5">Score</th>
                <th className="px-4 py-2.5">Severity</th>
                <th className="px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                    No organization alerts recorded yet. Submit a metric series via{" "}
                    <code>POST /api/v1/anomalies/detect</code> to generate tracked alerts.
                  </td>
                </tr>
              ) : (
                alerts.map((a) => (
                  <tr
                    key={a.id}
                    onClick={() => setSelectedAlert(a)}
                    className="cursor-pointer hover:bg-slate-50"
                  >
                    <td className="px-4 py-2.5 font-mono font-medium">{a.metric_name}</td>
                    <td className="px-4 py-2.5 tabular-nums">
                      {a.observed_value} / {a.expected_baseline}
                    </td>
                    <td className="px-4 py-2.5 tabular-nums">{a.anomaly_score}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={a.severity} />
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={a.status} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {selectedAlert && (
          <div className="rounded-lg border border-indigo-200 bg-indigo-50/30 p-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <strong className="text-slate-900">
                Investigation: {selectedAlert.metric_name} (score {selectedAlert.anomaly_score})
              </strong>
              <div className="flex flex-wrap gap-1.5">
                {["acknowledged", "investigating", "resolved", "false_positive"].map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => void handleUpdateAlert(selectedAlert.id, st)}
                    className="rounded border border-slate-300 bg-white px-2 py-1 font-medium capitalize hover:bg-slate-100"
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
                className="flex-1 rounded border border-slate-300 bg-white px-2.5 py-1.5"
              />
              <button
                type="button"
                disabled={!noteInput.trim()}
                onClick={() => void handleUpdateAlert(selectedAlert.id, undefined, noteInput)}
                className="rounded bg-indigo-600 px-3 py-1.5 font-medium text-white disabled:opacity-50"
              >
                Add Note
              </button>
            </div>
            {selectedAlert.investigation_notes.length > 0 && (
              <ul className="mt-3 space-y-1 text-slate-700">
                {selectedAlert.investigation_notes.map((n, idx) => (
                  <li key={idx}>
                    <strong>{n.author_name}:</strong> {n.note}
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
