import React, { useEffect, useState } from "react";
import { Activity, Database, Gauge } from "lucide-react";
import { apiClient } from "../api/client";
import { MetricCard } from "../components/MetricCard";
import { StatusBadge } from "../components/StatusBadge";
import { PageHeader } from "../components/ui";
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

  const mlCount = Object.keys(ml?.models ?? {}).length;
  const anomCount = Object.keys(anom?.datasets ?? {}).length;
  const totalModels = mlCount + anomCount + (nlp ? 4 : 0);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Management • MLOps Governance"
        title="Model Monitoring"
        description="Unified model lineage, dataset provenance, licenses, calibrated thresholds, and live evaluation metrics across ML, NLP, and anomaly detection engines."
      />

      {error && <div className="eip-alert-error">{error}</div>}

      <div className="grid gap-4 sm:grid-cols-3">
        <MetricCard
          title="Registered Models"
          value={String(totalModels)}
          subtitle="ML + NLP + Anomaly champions"
          icon={Gauge}
          accent="violet"
        />
        <MetricCard
          title="Predictive Tasks"
          value={String(mlCount)}
          subtitle="Classification, regression & forecast"
          icon={Activity}
          accent="emerald"
        />
        <MetricCard
          title="Anomaly Series"
          value={String(anomCount)}
          subtitle="NAB-calibrated thresholds"
          icon={Database}
          accent="cyan"
        />
      </div>

      {ml && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line bg-surface-card px-5 py-3 text-xs text-ink-secondary">
          <Database className="h-4 w-4 text-violet-400" />
          <span>MLflow Tracking Store:</span>
          <code className="break-all font-mono text-violet-300">{ml.mlflow_tracking_uri}</code>
        </div>
      )}

      <section className="eip-panel overflow-hidden">
        <div className="flex items-center gap-2 border-b border-line px-5 py-3.5">
          <Activity className="h-4 w-4 text-violet-400" />
          <h3 className="text-sm font-semibold text-ink-primary">Predictive ML Models (Phase 4)</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line-subtle text-xs">
            <thead className="eip-table-head">
              <tr>
                <th className="px-5 py-2.5">Task</th>
                <th className="px-5 py-2.5">Champion</th>
                <th className="px-5 py-2.5">Score</th>
                <th className="px-5 py-2.5">Dataset &amp; License</th>
                <th className="px-5 py-2.5">MLflow Run</th>
                <th className="px-5 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line-subtle">
              {Object.values(ml?.models ?? {}).map((m) => (
                <tr key={m.task_key} className="hover:bg-white/[0.02]">
                  <td className="px-5 py-3 font-medium text-ink-primary">{m.display_name}</td>
                  <td className="px-5 py-3 font-mono text-violet-300">{m.champion_model}</td>
                  <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">
                    {m.selection_metric}: <strong className="text-ink-primary">{m.champion_score}</strong>
                  </td>
                  <td className="px-5 py-3 text-ink-muted">
                    {m.dataset.version} ({m.dataset.license})
                  </td>
                  <td className="px-5 py-3 font-mono text-ink-muted">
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
        <section className="eip-panel overflow-hidden">
          <div className="border-b border-line px-5 py-3.5">
            <h3 className="text-sm font-semibold text-ink-primary">
              NLP &amp; Customer Intelligence Models (Phase 5)
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line-subtle text-xs">
              <thead className="eip-table-head">
                <tr>
                  <th className="px-5 py-2.5">Task</th>
                  <th className="px-5 py-2.5">Champion</th>
                  <th className="px-5 py-2.5">Macro F1</th>
                  <th className="px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                <tr className="hover:bg-white/[0.02]">
                  <td className="px-5 py-3 font-medium text-ink-primary">Sentiment (3-class)</td>
                  <td className="px-5 py-3 font-mono text-violet-300">{nlp.sentiment.champion_model}</td>
                  <td className="px-5 py-3 font-mono text-ink-primary tabular-nums">
                    {nlp.sentiment.three_class_comparisons[0]?.metrics.macro_f1}
                  </td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
                <tr className="hover:bg-white/[0.02]">
                  <td className="px-5 py-3 font-medium text-ink-primary">Ticket Category (6-class)</td>
                  <td className="px-5 py-3 font-mono text-violet-300">{nlp.ticket_category.champion_model}</td>
                  <td className="px-5 py-3 font-mono text-ink-primary tabular-nums">
                    {nlp.ticket_category.comparisons[0]?.metrics.macro_f1}
                  </td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
                <tr className="hover:bg-white/[0.02]">
                  <td className="px-5 py-3 font-medium text-ink-primary">Ticket Priority (3-class)</td>
                  <td className="px-5 py-3 font-mono text-violet-300">{nlp.ticket_priority.champion_model}</td>
                  <td className="px-5 py-3 font-mono text-ink-primary tabular-nums">
                    {nlp.ticket_priority.metrics.macro_f1}
                  </td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
                <tr className="hover:bg-white/[0.02]">
                  <td className="px-5 py-3 font-medium text-ink-primary">
                    Intent Detection ({nlp.intent_detection.num_intents} intents)
                  </td>
                  <td className="px-5 py-3 font-mono text-violet-300">{nlp.intent_detection.champion_model}</td>
                  <td className="px-5 py-3 font-mono text-ink-primary tabular-nums">
                    {nlp.intent_detection.macro_f1}
                  </td>
                  <td className="px-5 py-3"><StatusBadge status="ready" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      )}

      {anom && (
        <section className="eip-panel overflow-hidden">
          <div className="border-b border-line px-5 py-3.5">
            <h3 className="text-sm font-semibold text-ink-primary">
              Anomaly Detectors (Phase 6 — NAB)
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line-subtle text-xs">
              <thead className="eip-table-head">
                <tr>
                  <th className="px-5 py-2.5">Series</th>
                  <th className="px-5 py-2.5">Champion Algorithm</th>
                  <th className="px-5 py-2.5">Threshold</th>
                  <th className="px-5 py-2.5">Version</th>
                  <th className="px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line-subtle">
                {Object.values(anom.datasets).map((d) => (
                  <tr key={d.dataset_key} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-3 font-medium text-ink-primary">{d.title}</td>
                    <td className="px-5 py-3 font-mono text-violet-300">{d.champion_algorithm}</td>
                    <td className="px-5 py-3 font-mono text-ink-primary tabular-nums">{d.threshold}</td>
                    <td className="px-5 py-3 font-mono text-ink-muted">{d.version}</td>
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
