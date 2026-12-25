import React, { useEffect, useState } from "react";
import { Activity, Database } from "lucide-react";
import { apiClient } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { ModelCatalogResponse } from "../types/ml";
import type { NLPCatalogResponse } from "../types/nlp";

interface AnomalyCatalog {
  mlflow_tracking_uri: string;
  datasets: Record<
    string,
    {
      dataset_key: string;
      title: string;
      champion_algorithm: string;
      threshold: number;
      license: string;
      version: string;
      comparisons: Array<{ algorithm: string; metrics: { f1_score: number; fpr: number } }>;
    }
  >;
}

export const ModelMonitoringPage: React.FC = () => {
  const [ml, setMl] = useState<ModelCatalogResponse | null>(null);
  const [nlp, setNlp] = useState<NLPCatalogResponse | null>(null);
  const [anom, setAnom] = useState<AnomalyCatalog | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.allSettled([
      apiClient.get<ModelCatalogResponse>("/ml/models"),
      apiClient.get<NLPCatalogResponse>("/nlp/models"),
      apiClient.get<AnomalyCatalog>("/anomalies/models"),
    ])
      .then(([mRes, nRes, aRes]) => {
        if (mRes.status === "fulfilled") setMl(mRes.value.data);
        if (nRes.status === "fulfilled") setNlp(nRes.value.data);
        if (aRes.status === "fulfilled") setAnom(aRes.value.data);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load catalogs."));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          Model Monitoring &amp; MLflow Governance
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Unified lineage, dataset provenance, licenses, calibrated thresholds, and live evaluation
          metrics across all trained ML, NLP, and anomaly detection models.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {ml && (
        <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-5 py-3 text-xs text-slate-700 shadow-sm">
          <Database className="h-4 w-4 text-indigo-600" />
          <span>MLflow Tracking Store:</span>
          <code className="font-mono text-indigo-700">{ml.mlflow_tracking_uri}</code>
        </div>
      )}

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center gap-2 border-b border-slate-100 px-6 py-4">
          <Activity className="h-4 w-4 text-indigo-600" />
          <h3 className="text-sm font-semibold text-slate-900">Predictive ML Models (Phase 4)</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left uppercase text-slate-500">
              <tr>
                <th className="px-5 py-2.5">Task</th>
                <th className="px-5 py-2.5">Champion</th>
                <th className="px-5 py-2.5">Score</th>
                <th className="px-5 py-2.5">Dataset &amp; License</th>
                <th className="px-5 py-2.5">MLflow Run</th>
                <th className="px-5 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {Object.values(ml?.models ?? {}).map((m) => (
                <tr key={m.task_key}>
                  <td className="px-5 py-3 font-medium text-slate-900">{m.display_name}</td>
                  <td className="px-5 py-3 font-mono text-indigo-700">{m.champion_model}</td>
                  <td className="px-5 py-3 tabular-nums">
                    {m.selection_metric}: <strong>{m.champion_score}</strong>
                  </td>
                  <td className="px-5 py-3 text-slate-600">
                    {m.dataset.version} ({m.dataset.license})
                  </td>
                  <td className="px-5 py-3 font-mono text-slate-500">
                    {m.mlflow_run_id.slice(0, 10)}
                  </td>
                  <td className="px-5 py-3">
                    <StatusBadge status="ready" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {nlp && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-6 py-4">
            <h3 className="text-sm font-semibold text-slate-900">NLP &amp; Customer Intelligence Models (Phase 5)</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-2.5">Task</th>
                  <th className="px-5 py-2.5">Champion</th>
                  <th className="px-5 py-2.5">Macro F1</th>
                  <th className="px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                <tr>
                  <td className="px-5 py-3 font-medium">Sentiment (3-class)</td>
                  <td className="px-5 py-3 font-mono">{nlp.sentiment.champion_model}</td>
                  <td className="px-5 py-3 tabular-nums">
                    {nlp.sentiment.three_class_comparisons[0]?.metrics.macro_f1}
                  </td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Ticket Category (6-class)</td>
                  <td className="px-5 py-3 font-mono">{nlp.ticket_category.champion_model}</td>
                  <td className="px-5 py-3 tabular-nums">
                    {nlp.ticket_category.comparisons[0]?.metrics.macro_f1}
                  </td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Ticket Priority (3-class)</td>
                  <td className="px-5 py-3 font-mono">{nlp.ticket_priority.champion_model}</td>
                  <td className="px-5 py-3 tabular-nums">{nlp.ticket_priority.metrics.macro_f1}</td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
                <tr>
                  <td className="px-5 py-3 font-medium">Intent Detection ({nlp.intent_detection.num_intents} intents)</td>
                  <td className="px-5 py-3 font-mono">{nlp.intent_detection.champion_model}</td>
                  <td className="px-5 py-3 tabular-nums">{nlp.intent_detection.macro_f1}</td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      )}

      {anom && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-6 py-4">
            <h3 className="text-sm font-semibold text-slate-900">Anomaly Detectors (Phase 6 — NAB)</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-2.5">Series</th>
                  <th className="px-5 py-2.5">Champion Algorithm</th>
                  <th className="px-5 py-2.5">Threshold</th>
                  <th className="px-5 py-2.5">Version</th>
                  <th className="px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {Object.values(anom.datasets).map((d) => (
                  <tr key={d.dataset_key}>
                    <td className="px-5 py-3 font-medium">{d.title}</td>
                    <td className="px-5 py-3 font-mono text-indigo-700">{d.champion_algorithm}</td>
                    <td className="px-5 py-3 tabular-nums">{d.threshold}</td>
                    <td className="px-5 py-3 font-mono text-slate-500">{d.version}</td>
                    <td className="px-5 py-3"><StatusBadge status="ready" /></td>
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
