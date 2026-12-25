import { apiClient } from "./client";
import type {
  ClassificationPredictionResult,
  ForecastResponse,
  ModelCatalogResponse,
  PredictionHistoryItem,
  RegressionPredictionResult,
} from "../types/ml";

export async function fetchModelCatalog(): Promise<ModelCatalogResponse> {
  const { data } = await apiClient.get<ModelCatalogResponse>("/ml/models");
  return data;
}

export async function runClassificationInference(
  taskKey: string,
  features: Record<string, string | number>
): Promise<ClassificationPredictionResult> {
  const { data } = await apiClient.post<ClassificationPredictionResult>(
    "/ml/predict/classification",
    { task_key: taskKey, features }
  );
  return data;
}

export async function runRegressionInference(
  taskKey: string,
  features: Record<string, string | number>
): Promise<RegressionPredictionResult> {
  const { data } = await apiClient.post<RegressionPredictionResult>(
    "/ml/predict/regression",
    { task_key: taskKey, features }
  );
  return data;
}

export async function runForecast(taskKey: string, horizon: number): Promise<ForecastResponse> {
  const { data } = await apiClient.post<ForecastResponse>("/ml/forecast", {
    task_key: taskKey,
    horizon,
  });
  return data;
}

export async function fetchPredictionHistory(limit = 50): Promise<PredictionHistoryItem[]> {
  const { data } = await apiClient.get<PredictionHistoryItem[]>("/ml/predictions", {
    params: { limit },
  });
  return data;
}
