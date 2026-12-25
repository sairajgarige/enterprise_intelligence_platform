export interface DatasetMetadata {
  key: string;
  title: string;
  version: string;
  source_name: string;
  source_url: string;
  license: string;
  row_count: number;
  limitations: string;
}

export interface ModelComparisonRow {
  model_name: string;
  metrics: Record<string, number>;
  mlflow_run_id: string;
}

export interface FeatureImportanceItem {
  feature: string;
  importance: number;
  method: string;
}

export interface CatalogModelEntry {
  task_key: string;
  task_type: "classification" | "regression" | "forecasting";
  display_name: string;
  champion_model: string;
  selection_metric: string;
  champion_score: number;
  mlflow_run_id: string;
  artifact_path: string;
  freq?: string;
  horizon?: number;
  dataset: DatasetMetadata;
  numeric_features?: string[];
  categorical_features?: string[];
  sample_input?: Record<string, string | number>;
  comparisons: ModelComparisonRow[];
  feature_importance: FeatureImportanceItem[];
  trained_at: string;
}

export interface ModelCatalogResponse {
  generated_at: string;
  mlflow_tracking_uri: string;
  random_seed: number;
  models: Record<string, CatalogModelEntry>;
}

export interface ShapContribution {
  feature: string;
  impact: number;
}

export interface ClassificationPredictionResult {
  prediction_id: string;
  task_key: string;
  model_name: string;
  predicted_class: number;
  predicted_label: string;
  positive_probability: number;
  confidence_score: number;
  explanation: {
    method: string;
    base_value?: number;
    contributions: ShapContribution[];
  };
  latency_ms: number;
}

export interface RegressionPredictionResult {
  prediction_id: string;
  task_key: string;
  model_name: string;
  predicted_value: number;
  explanation: {
    method: string;
    base_value?: number;
    contributions: ShapContribution[];
  };
  latency_ms: number;
}

export interface ForecastResponse {
  prediction_id: string;
  task_key: string;
  model_name: string;
  freq: string;
  horizon: number;
  history: Array<{ date: string; actual: number }>;
  backtest: Array<{ date: string; actual: number; predicted: number }>;
  forecast: Array<{
    date: string;
    forecast: number;
    lower_bound: number;
    upper_bound: number;
  }>;
  dataset: DatasetMetadata;
  comparisons: ModelComparisonRow[];
  latency_ms: number;
}

export interface PredictionHistoryItem {
  id: string;
  task_type: string;
  model_id: string | null;
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown>;
  confidence_score: number | null;
  latency_ms: number | null;
  created_at: string;
}
