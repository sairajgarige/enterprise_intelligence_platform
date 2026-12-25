import React, { useCallback, useEffect, useMemo, useState } from "react";
import { BarChart3, History, LineChart as LineChartIcon, Play, RefreshCw } from "lucide-react";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  fetchModelCatalog,
  fetchPredictionHistory,
  runClassificationInference,
  runForecast,
  runRegressionInference,
} from "../api/ml";
import { StatusBadge } from "../components/StatusBadge";
import type {
  CatalogModelEntry,
  ClassificationPredictionResult,
  ForecastResponse,
  ModelCatalogResponse,
  PredictionHistoryItem,
  RegressionPredictionResult,
} from "../types/ml";

type TabId = "models" | "forecast" | "predict" | "history";

export const ModelsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabId>("models");
  const [catalog, setCatalog] = useState<ModelCatalogResponse | null>(null);
  const [selectedTaskKey, setSelectedTaskKey] = useState<string>("business_classification");
  const [forecastTaskKey, setForecastTaskKey] = useState<string>("sales_forecasting");
  const [forecastHorizon, setForecastHorizon] = useState<number>(12);
  const [forecastData, setForecastData] = useState<ForecastResponse | null>(null);
  const [history, setHistory] = useState<PredictionHistoryItem[]>([]);

  const [predictTaskKey, setPredictTaskKey] = useState<string>("business_classification");
  const [featureValues, setFeatureValues] = useState<Record<string, string>>({});
  const [classResult, setClassResult] = useState<ClassificationPredictionResult | null>(null);
  const [regResult, setRegResult] = useState<RegressionPredictionResult | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCatalog = useCallback(async () => {
    setError(null);
    try {
      const data = await fetchModelCatalog();
      setCatalog(data);
      const keys = Object.keys(data.models);
      if (keys.length > 0 && !data.models[selectedTaskKey]) {
        setSelectedTaskKey(keys[0]);
      }
      const pEntry = data.models[predictTaskKey];
      if (pEntry?.sample_input) {
        const init: Record<string, string> = {};
        for (const [k, v] of Object.entries(pEntry.sample_input)) {
          init[k] = String(v ?? "");
        }
        setFeatureValues(init);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ML model catalog.");
    }
  }, [selectedTaskKey, predictTaskKey]);

  const loadHistory = useCallback(async () => {
    try {
      const items = await fetchPredictionHistory(50);
      setHistory(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load prediction history.");
    }
  }, []);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  useEffect(() => {
    if (activeTab === "history") {
      void loadHistory();
    }
  }, [activeTab, loadHistory]);

  const modelList: CatalogModelEntry[] = useMemo(
    () => (catalog ? Object.values(catalog.models) : []),
    [catalog]
  );
  const activeModel = catalog?.models[selectedTaskKey];
  const predictModel = catalog?.models[predictTaskKey];
  const forecastModels = modelList.filter((m) => m.task_type === "forecasting");
  const tabularModels = modelList.filter((m) => m.task_type !== "forecasting");

  const handleSelectPredictTask = (taskKey: string) => {
    setPredictTaskKey(taskKey);
    setClassResult(null);
    setRegResult(null);
    const entry = catalog?.models[taskKey];
    if (entry?.sample_input) {
      const next: Record<string, string> = {};
      for (const [k, v] of Object.entries(entry.sample_input)) {
        next[k] = String(v ?? "");
      }
      setFeatureValues(next);
    }
  };

  const handleGenerateForecast = async () => {
    setError(null);
    setLoading(true);
    try {
      const res = await runForecast(forecastTaskKey, forecastHorizon);
      setForecastData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Forecast generation failed.");
    } finally {
      setLoading(false);
    }
  };

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!predictModel) return;
    setError(null);
    setLoading(true);
    setClassResult(null);
    setRegResult(null);

    try {
      const numericSet = new Set(predictModel.numeric_features ?? []);
      const payload: Record<string, string | number> = {};
      for (const [k, v] of Object.entries(featureValues)) {
        payload[k] = numericSet.has(k) ? Number(v) : v;
      }
      if (predictModel.task_type === "classification") {
        const res = await runClassificationInference(predictTaskKey, payload);
        setClassResult(res);
      } else {
        const res = await runRegressionInference(predictTaskKey, payload);
        setRegResult(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Prediction failed.");
    } finally {
      setLoading(false);
    }
  };

  const combinedForecastSeries = useMemo(() => {
    if (!forecastData) return [];
    const backtestMap = new Map(forecastData.backtest.map((b) => [b.date, b.predicted]));
    const rows: Array<{
      date: string;
      actual?: number;
      backtest?: number;
      forecast?: number;
      upper?: number;
      lower?: number;
    }> = forecastData.history.map((h) => ({
      date: h.date,
      actual: h.actual,
      backtest: backtestMap.get(h.date),
    }));
    for (const f of forecastData.forecast) {
      rows.push({
        date: f.date,
        forecast: f.forecast,
        upper: f.upper_bound,
        lower: f.lower_bound,
      });
    }
    return rows;
  }, [forecastData]);

  const activeShap = classResult?.explanation?.contributions ?? regResult?.explanation?.contributions ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Predictive Analytics &amp; Model Registry
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            MLflow-tracked models trained on documented public datasets with real SHAP explanations.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadCatalog()}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-4 w-4" />
          Reload Catalog
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: "models", label: "Model Comparison", icon: BarChart3 },
          { id: "forecast", label: "Forecasting", icon: LineChartIcon },
          { id: "predict", label: "Live Inference & SHAP", icon: Play },
          { id: "history", label: "Prediction History", icon: History },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setActiveTab(id as TabId)}
            className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
              activeTab === id
                ? "bg-indigo-600 text-white"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {activeTab === "models" && (
        <div className="space-y-6">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {modelList.map((m) => (
              <button
                key={m.task_key}
                type="button"
                onClick={() => setSelectedTaskKey(m.task_key)}
                className={`rounded-xl border p-4 text-left transition ${
                  selectedTaskKey === m.task_key
                    ? "border-indigo-500 bg-indigo-50/40 ring-1 ring-indigo-300"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                  {m.task_type}
                </p>
                <p className="mt-1 truncate text-sm font-semibold text-slate-900">
                  {m.display_name}
                </p>
                <p className="mt-2 font-mono text-xs text-indigo-700">
                  {m.champion_model}
                </p>
                <p className="mt-0.5 text-xs text-slate-600 tabular-nums">
                  {m.selection_metric}: <strong>{m.champion_score}</strong>
                </p>
              </button>
            ))}
          </div>

          {activeModel && (
            <>
              <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
                  <div>
                    <h3 className="text-base font-semibold text-slate-900">
                      {activeModel.display_name}
                    </h3>
                    <p className="mt-1 text-xs text-slate-600">
                      Dataset: <strong>{activeModel.dataset.title}</strong> ({activeModel.dataset.license}, v{activeModel.dataset.version}, {activeModel.dataset.row_count} rows)
                    </p>
                    <p className="mt-1 text-xs text-slate-500">{activeModel.dataset.limitations}</p>
                  </div>
                  <div className="text-right">
                    <StatusBadge status="ready" />
                    <p className="mt-1 font-mono text-[10px] text-slate-500">
                      MLflow: {activeModel.mlflow_run_id.slice(0, 12)}
                    </p>
                  </div>
                </div>

                <div className="mt-4 overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-sm">
                    <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wider text-slate-500">
                      <tr>
                        <th className="px-4 py-2.5">Model</th>
                        {Object.keys(activeModel.comparisons[0]?.metrics ?? {}).map((metric) => (
                          <th key={metric} className="px-4 py-2.5">
                            {metric}
                          </th>
                        ))}
                        <th className="px-4 py-2.5">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {activeModel.comparisons.map((row) => (
                        <tr key={row.model_name}>
                          <td className="px-4 py-3 font-mono text-xs font-medium text-slate-900">
                            {row.model_name}
                          </td>
                          {Object.values(row.metrics).map((val, idx) => (
                            <td key={idx} className="px-4 py-3 text-xs text-slate-700 tabular-nums">
                              {val}
                            </td>
                          ))}
                          <td className="px-4 py-3">
                            {row.model_name === activeModel.champion_model ? (
                              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 ring-1 ring-emerald-600/20">
                                Champion
                              </span>
                            ) : (
                              <span className="text-xs text-slate-400">Candidate</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              {activeModel.feature_importance.length > 0 && (
                <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">
                    Global Feature Importance ({activeModel.feature_importance[0]?.method.toUpperCase()})
                  </h3>
                  <p className="text-xs text-slate-500">
                    Champion model: {activeModel.champion_model}
                  </p>
                  <div className="mt-4 h-72 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={[...activeModel.feature_importance].reverse()}
                        layout="vertical"
                        margin={{ left: 80, right: 20, top: 8, bottom: 8 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis type="number" tick={{ fontSize: 11 }} />
                        <YAxis
                          type="category"
                          dataKey="feature"
                          width={160}
                          tick={{ fontSize: 11 }}
                        />
                        <Tooltip />
                        <Bar dataKey="importance" fill="#4f46e5" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>
              )}
            </>
          )}
        </div>
      )}

      {activeTab === "forecast" && (
        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-end gap-4">
            <div className="min-w-[240px]">
              <label className="block text-xs font-medium text-slate-600">Forecasting Series</label>
              <select
                value={forecastTaskKey}
                onChange={(e) => setForecastTaskKey(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {forecastModels.map((m) => (
                  <option key={m.task_key} value={m.task_key}>
                    {m.display_name} ({m.champion_model})
                  </option>
                ))}
              </select>
            </div>
            <div className="w-36">
              <label className="block text-xs font-medium text-slate-600">Horizon Steps</label>
              <input
                type="number"
                min={1}
                max={60}
                value={forecastHorizon}
                onChange={(e) => setForecastHorizon(Number(e.target.value))}
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="button"
              disabled={loading}
              onClick={() => void handleGenerateForecast()}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {loading ? "Forecasting…" : "Generate Forecast"}
            </button>
          </div>

          <div className="h-80 w-full pt-2">
            {combinedForecastSeries.length === 0 ? (
              <div className="flex h-full items-center justify-center rounded-lg border border-dashed border-slate-200 text-sm text-slate-500">
                Click "Generate Forecast" to run live out-of-sample forecasting on real public data.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={combinedForecastSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={24} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Area
                    type="monotone"
                    dataKey="upper"
                    name="Upper 95% CI"
                    stroke="none"
                    fill="#c7d2fe"
                    fillOpacity={0.45}
                  />
                  <Area
                    type="monotone"
                    dataKey="lower"
                    name="Lower 95% CI"
                    stroke="none"
                    fill="#ffffff"
                    fillOpacity={1}
                  />
                  <Line
                    type="monotone"
                    dataKey="actual"
                    name="Historical Actual"
                    stroke="#0f172a"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="backtest"
                    name="Backtest Pred"
                    stroke="#059669"
                    strokeWidth={1.8}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="forecast"
                    name="Future Forecast"
                    stroke="#4f46e5"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            )}
          </div>
        </section>
      )}

      {activeTab === "predict" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">Run Live Model Inference</h3>
            <div className="mt-3">
              <label className="block text-xs font-medium text-slate-600">Select Model Task</label>
              <select
                value={predictTaskKey}
                onChange={(e) => handleSelectPredictTask(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {tabularModels.map((m) => (
                  <option key={m.task_key} value={m.task_key}>
                    {m.display_name} ({m.task_type} • {m.champion_model})
                  </option>
                ))}
              </select>
            </div>

            <form onSubmit={handlePredict} className="mt-4 space-y-3">
              <div className="grid max-h-80 grid-cols-2 gap-3 overflow-y-auto pr-1">
                {Object.entries(featureValues).map(([key, val]) => (
                  <div key={key}>
                    <label className="block truncate text-[11px] font-medium text-slate-600">
                      {key}
                    </label>
                    <input
                      type="text"
                      value={val}
                      onChange={(e) =>
                        setFeatureValues((prev) => ({ ...prev, [key]: e.target.value }))
                      }
                      className="mt-1 block w-full rounded-md border border-slate-300 px-2.5 py-1.5 font-mono text-xs"
                    />
                  </div>
                ))}
              </div>
              <button
                type="submit"
                disabled={loading || !predictModel}
                className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                {loading ? "Computing prediction & SHAP…" : "Predict with SHAP Explanation"}
              </button>
            </form>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">Prediction &amp; Local SHAP Attribution</h3>

            {!classResult && !regResult && (
              <p className="py-12 text-center text-xs text-slate-500">
                Submit a feature vector on the left to inspect real model output and SHAP attributions.
              </p>
            )}

            {classResult && (
              <div className="mt-4 space-y-3 rounded-lg border border-indigo-100 bg-indigo-50/50 p-4">
                <p className="text-xs font-medium uppercase tracking-wider text-indigo-600">
                  {classResult.model_name} • {classResult.latency_ms} ms
                </p>
                <p className="text-2xl font-semibold text-slate-900">
                  {classResult.predicted_label}
                </p>
                <p className="text-xs text-slate-600 tabular-nums">
                  Positive probability: <strong>{(classResult.positive_probability * 100).toFixed(1)}%</strong> • Confidence:{" "}
                  <strong>{(classResult.confidence_score * 100).toFixed(1)}%</strong>
                </p>
              </div>
            )}

            {regResult && (
              <div className="mt-4 space-y-2 rounded-lg border border-emerald-100 bg-emerald-50/50 p-4">
                <p className="text-xs font-medium uppercase tracking-wider text-emerald-700">
                  {regResult.model_name} • {regResult.latency_ms} ms
                </p>
                <p className="text-2xl font-semibold text-slate-900 tabular-nums">
                  {regResult.predicted_value}
                </p>
              </div>
            )}

            {activeShap.length > 0 && (
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={activeShap}
                    layout="vertical"
                    margin={{ left: 70, right: 16, top: 8, bottom: 8 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="feature" width={140} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="impact" radius={[0, 4, 4, 0]}>
                      {activeShap.map((entry, idx) => (
                        <Cell key={idx} fill={entry.impact >= 0 ? "#4f46e5" : "#e11d48"} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>
        </div>
      )}

      {activeTab === "history" && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3">Timestamp</th>
                  <th className="px-5 py-3">Task</th>
                  <th className="px-5 py-3">Output Summary</th>
                  <th className="px-5 py-3">Confidence</th>
                  <th className="px-5 py-3">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-5 py-8 text-center text-xs text-slate-500">
                      No predictions recorded yet for this organization.
                    </td>
                  </tr>
                ) : (
                  history.map((item) => (
                    <tr key={item.id}>
                      <td className="whitespace-nowrap px-5 py-3 font-mono text-xs text-slate-600">
                        {new Date(item.created_at).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 font-mono text-xs font-medium text-slate-900">
                        {item.task_type}
                      </td>
                      <td className="px-5 py-3 font-mono text-xs text-slate-600">
                        {JSON.stringify(item.output_payload)}
                      </td>
                      <td className="px-5 py-3 text-xs tabular-nums text-slate-700">
                        {item.confidence_score != null
                          ? `${(item.confidence_score * 100).toFixed(1)}%`
                          : "—"}
                      </td>
                      <td className="px-5 py-3 text-xs tabular-nums text-slate-600">
                        {item.latency_ms != null ? `${item.latency_ms} ms` : "—"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
};
