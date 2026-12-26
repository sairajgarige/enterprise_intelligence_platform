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
import { Button, ChartCard, EmptyState, PageHeader, Tabs } from "../components/ui";
import {
  CHART_COLORS,
  DARK_AXIS_LINE,
  DARK_AXIS_TICK,
  DARK_TOOLTIP_STYLE,
} from "../lib/chartTheme";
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
      range?: [number, number];
    }> = forecastData.history.map((h) => ({
      date: h.date,
      actual: h.actual,
      backtest: backtestMap.get(h.date),
    }));
    for (const f of forecastData.forecast) {
      rows.push({
        date: f.date,
        forecast: f.forecast,
        range: [f.lower_bound, f.upper_bound],
      });
    }
    return rows;
  }, [forecastData]);

  const activeShap =
    classResult?.explanation?.contributions ?? regResult?.explanation?.contributions ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Intelligence • MLflow Model Registry"
        title="Predictive Analytics"
        description="MLflow-tracked classification, regression, and time-series forecasting models trained on documented public datasets with exact SHAP attributions."
        actions={
          <Button
            variant="secondary"
            onClick={() => void loadCatalog()}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Reload Catalog
          </Button>
        }
      />

      {error && <div className="eip-alert-error">{error}</div>}

      <Tabs<TabId>
        value={activeTab}
        onChange={setActiveTab}
        options={[
          { id: "models", label: "Model Comparison", icon: BarChart3 },
          { id: "forecast", label: "Forecasting", icon: LineChartIcon },
          { id: "predict", label: "Live Inference & SHAP", icon: Play },
          { id: "history", label: "Prediction History", icon: History },
        ]}
      />

      {activeTab === "models" && (
        <div className="space-y-6">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {modelList.map((m) => {
              const selected = selectedTaskKey === m.task_key;
              return (
                <button
                  key={m.task_key}
                  type="button"
                  onClick={() => setSelectedTaskKey(m.task_key)}
                  className={`rounded-xl border p-4 text-left transition ${
                    selected
                      ? "border-violet-500/50 bg-violet-500/[0.09] shadow-panel"
                      : "border-line bg-surface-card hover:border-line-strong hover:bg-surface-elevated"
                  }`}
                >
                  <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-muted">
                    {m.task_type}
                  </p>
                  <p className="mt-1.5 truncate text-sm font-semibold text-ink-primary">
                    {m.display_name}
                  </p>
                  <p className="mt-2 truncate font-mono text-[11px] text-violet-300">
                    {m.champion_model}
                  </p>
                  <p className="mt-1 text-xs text-ink-secondary tabular-nums">
                    {m.selection_metric}:{" "}
                    <span className="font-mono font-semibold text-ink-primary">
                      {m.champion_score}
                    </span>
                  </p>
                </button>
              );
            })}
          </div>

          {activeModel && (
            <>
              <section className="eip-panel overflow-hidden">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-line px-6 py-5">
                  <div>
                    <h3 className="text-base font-semibold text-ink-primary">
                      {activeModel.display_name}
                    </h3>
                    <p className="mt-1 text-xs text-ink-secondary">
                      Dataset: <strong className="text-ink-primary">{activeModel.dataset.title}</strong>{" "}
                      ({activeModel.dataset.license}, v{activeModel.dataset.version},{" "}
                      {activeModel.dataset.row_count.toLocaleString()} rows)
                    </p>
                    <p className="mt-1 text-xs text-ink-muted">{activeModel.dataset.limitations}</p>
                  </div>
                  <div className="text-right">
                    <StatusBadge status="ready" />
                    <p className="mt-1.5 font-mono text-[10.5px] text-ink-muted">
                      MLflow: {activeModel.mlflow_run_id.slice(0, 12)}
                    </p>
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-line-subtle text-sm">
                    <thead className="eip-table-head">
                      <tr>
                        <th className="px-5 py-3">Model</th>
                        {Object.keys(activeModel.comparisons[0]?.metrics ?? {}).map((metric) => (
                          <th key={metric} className="px-5 py-3">
                            {metric}
                          </th>
                        ))}
                        <th className="px-5 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="eip-table-body">
                      {activeModel.comparisons.map((row) => {
                        const isChamp = row.model_name === activeModel.champion_model;
                        return (
                          <tr
                            key={row.model_name}
                            className={`transition hover:bg-white/[0.02] ${
                              isChamp ? "bg-emerald-500/[0.03]" : ""
                            }`}
                          >
                            <td className="px-5 py-3 font-mono text-xs font-medium text-ink-primary">
                              {row.model_name}
                            </td>
                            {Object.values(row.metrics).map((val, idx) => (
                              <td
                                key={idx}
                                className="px-5 py-3 font-mono text-xs text-ink-secondary tabular-nums"
                              >
                                {val}
                              </td>
                            ))}
                            <td className="px-5 py-3">
                              {isChamp ? (
                                <span className="rounded-full bg-emerald-500/12 px-2.5 py-0.5 text-[11px] font-medium text-emerald-300 ring-1 ring-inset ring-emerald-500/25">
                                  Champion
                                </span>
                              ) : (
                                <span className="text-xs text-ink-muted">Candidate</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </section>

              {activeModel.feature_importance.length > 0 && (
                <ChartCard
                  title={`Global Feature Importance (${activeModel.feature_importance[0]?.method.toUpperCase()})`}
                  subtitle={`Champion model: ${activeModel.champion_model}`}
                >
                  <div className="h-72 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={[...activeModel.feature_importance].reverse()}
                        layout="vertical"
                        margin={{ left: 60, right: 20, top: 8, bottom: 8 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
                        <XAxis type="number" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                        <YAxis
                          type="category"
                          dataKey="feature"
                          width={160}
                          tick={{ fill: "#A1A1AA", fontSize: 11 }}
                          axisLine={false}
                          tickLine={false}
                        />
                        <Tooltip {...DARK_TOOLTIP_STYLE} />
                        <Bar dataKey="importance" name="Importance" fill={CHART_COLORS.violet} radius={[0, 6, 6, 0]} barSize={16} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              )}
            </>
          )}
        </div>
      )}

      {activeTab === "forecast" && (
        <ChartCard
          title="Out-of-Sample Time-Series Forecast"
          subtitle="Distinct visual separation between historical actuals, backtest predictions, future forecast, and 95% confidence band."
        >
          <div className="mb-5 flex flex-wrap items-end gap-3">
            <div className="min-w-[260px]">
              <label className="eip-label mb-1.5">Forecasting Series</label>
              <select
                value={forecastTaskKey}
                onChange={(e) => setForecastTaskKey(e.target.value)}
                className="eip-select w-full"
              >
                {forecastModels.map((m) => (
                  <option key={m.task_key} value={m.task_key}>
                    {m.display_name} ({m.champion_model})
                  </option>
                ))}
              </select>
            </div>
            <div className="w-36">
              <label className="eip-label mb-1.5">Horizon Steps</label>
              <input
                type="number"
                min={1}
                max={60}
                value={forecastHorizon}
                onChange={(e) => setForecastHorizon(Number(e.target.value))}
                className="eip-input font-mono"
              />
            </div>
            <Button
              variant="primary"
              loading={loading}
              onClick={() => void handleGenerateForecast()}
              icon={<LineChartIcon className="h-4 w-4" />}
            >
              {loading ? "Forecasting…" : "Generate Forecast"}
            </Button>
          </div>

          <div className="h-[340px] w-full">
            {combinedForecastSeries.length === 0 ? (
              <EmptyState
                icon={LineChartIcon}
                title="No forecast generated yet"
                description='Click "Generate Forecast" to execute live forecasting on real public time-series data.'
              />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={combinedForecastSeries} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                  <XAxis dataKey="date" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} minTickGap={24} />
                  <YAxis tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                  <Tooltip {...DARK_TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: "11px", color: "#A1A1AA" }} />
                  <Area
                    type="monotone"
                    dataKey="range"
                    name="95% Confidence Interval"
                    stroke="none"
                    fill={CHART_COLORS.violet}
                    fillOpacity={0.18}
                  />
                  <Line
                    type="monotone"
                    dataKey="actual"
                    name="Historical Actual"
                    stroke="#E4E4E7"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="backtest"
                    name="Backtest Prediction"
                    stroke={CHART_COLORS.emerald}
                    strokeWidth={1.8}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="forecast"
                    name="Future Forecast"
                    stroke={CHART_COLORS.violet}
                    strokeWidth={2.5}
                    dot={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            )}
          </div>
        </ChartCard>
      )}

      {activeTab === "predict" && (
        <div className="grid gap-5 lg:grid-cols-2">
          <section className="eip-panel p-6">
            <h3 className="text-sm font-semibold text-ink-primary">Run Live Model Inference</h3>
            <p className="mt-0.5 text-xs text-ink-muted">
              Computes real predictions and per-feature SHAP contributions.
            </p>
            <div className="mt-4">
              <label className="eip-label mb-1.5">Select Model Task</label>
              <select
                value={predictTaskKey}
                onChange={(e) => handleSelectPredictTask(e.target.value)}
                className="eip-select w-full"
              >
                {tabularModels.map((m) => (
                  <option key={m.task_key} value={m.task_key}>
                    {m.display_name} ({m.task_type} • {m.champion_model})
                  </option>
                ))}
              </select>
            </div>

            <form onSubmit={handlePredict} className="mt-4 space-y-4">
              <div className="grid max-h-80 grid-cols-2 gap-3 overflow-y-auto pr-1">
                {Object.entries(featureValues).map(([key, val]) => (
                  <div key={key}>
                    <label className="mb-1 block truncate font-mono text-[10.5px] text-ink-muted">
                      {key}
                    </label>
                    <input
                      type="text"
                      value={val}
                      onChange={(e) =>
                        setFeatureValues((prev) => ({ ...prev, [key]: e.target.value }))
                      }
                      className="eip-input py-1.5 font-mono text-xs"
                    />
                  </div>
                ))}
              </div>
              <Button
                type="submit"
                variant="primary"
                loading={loading}
                disabled={!predictModel}
                className="w-full"
                icon={<Play className="h-3.5 w-3.5" />}
              >
                {loading ? "Computing prediction & SHAP…" : "Predict with SHAP Explanation"}
              </Button>
            </form>
          </section>

          <section className="eip-panel p-6">
            <h3 className="text-sm font-semibold text-ink-primary">
              Prediction &amp; Local SHAP Attribution
            </h3>

            {!classResult && !regResult && (
              <div className="mt-6">
                <EmptyState
                  icon={BarChart3}
                  title="No inference run yet"
                  description="Submit a feature vector on the left to inspect model outputs and SHAP attributions."
                />
              </div>
            )}

            {classResult && (
              <div className="mt-4 space-y-2 rounded-xl border border-violet-500/25 bg-violet-500/[0.07] p-4">
                <p className="font-mono text-[10.5px] uppercase tracking-wider text-violet-300">
                  {classResult.model_name} • {classResult.latency_ms} ms
                </p>
                <p className="text-2xl font-semibold text-ink-primary">
                  {classResult.predicted_label}
                </p>
                <p className="text-xs text-ink-secondary tabular-nums">
                  Positive probability:{" "}
                  <strong className="font-mono text-ink-primary">
                    {(classResult.positive_probability * 100).toFixed(1)}%
                  </strong>{" "}
                  • Confidence:{" "}
                  <strong className="font-mono text-ink-primary">
                    {(classResult.confidence_score * 100).toFixed(1)}%
                  </strong>
                </p>
              </div>
            )}

            {regResult && (
              <div className="mt-4 space-y-2 rounded-xl border border-emerald-500/25 bg-emerald-500/[0.07] p-4">
                <p className="font-mono text-[10.5px] uppercase tracking-wider text-emerald-300">
                  {regResult.model_name} • {regResult.latency_ms} ms
                </p>
                <p className="text-2xl font-semibold text-ink-primary tabular-nums">
                  {regResult.predicted_value}
                </p>
              </div>
            )}

            {activeShap.length > 0 && (
              <div className="mt-5 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={activeShap}
                    layout="vertical"
                    margin={{ left: 40, right: 16, top: 8, bottom: 8 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
                    <XAxis type="number" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      width={140}
                      tick={{ fill: "#A1A1AA", fontSize: 10.5 }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <Tooltip {...DARK_TOOLTIP_STYLE} />
                    <Bar dataKey="impact" name="SHAP Impact" radius={[0, 4, 4, 0]} barSize={14}>
                      {activeShap.map((entry, idx) => (
                        <Cell
                          key={idx}
                          fill={entry.impact >= 0 ? CHART_COLORS.violet : CHART_COLORS.coral}
                        />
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
        <section className="eip-panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line-subtle text-sm">
              <thead className="eip-table-head">
                <tr>
                  <th className="px-5 py-3">Timestamp</th>
                  <th className="px-5 py-3">Task</th>
                  <th className="px-5 py-3">Output Summary</th>
                  <th className="px-5 py-3">Confidence</th>
                  <th className="px-5 py-3 text-right">Latency</th>
                </tr>
              </thead>
              <tbody className="eip-table-body">
                {history.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="p-8">
                      <EmptyState
                        compact
                        icon={History}
                        title="No predictions recorded yet"
                        description="Run a live inference or forecast to log organization-scoped history."
                      />
                    </td>
                  </tr>
                ) : (
                  history.map((item) => (
                    <tr key={item.id} className="transition hover:bg-white/[0.02]">
                      <td className="whitespace-nowrap px-5 py-3 font-mono text-xs text-ink-muted">
                        {new Date(item.created_at).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 font-mono text-xs font-medium text-violet-300">
                        {item.task_type}
                      </td>
                      <td className="max-w-md truncate px-5 py-3 font-mono text-xs text-ink-secondary">
                        {JSON.stringify(item.output_payload)}
                      </td>
                      <td className="px-5 py-3 font-mono text-xs text-ink-primary tabular-nums">
                        {item.confidence_score != null
                          ? `${(item.confidence_score * 100).toFixed(1)}%`
                          : "—"}
                      </td>
                      <td className="px-5 py-3 text-right font-mono text-xs text-ink-muted tabular-nums">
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
