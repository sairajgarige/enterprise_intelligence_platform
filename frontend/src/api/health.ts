import { apiClient } from "./client";
import type { HealthCheckResponse, PlatformInfoResponse } from "../types/api";

export interface MeasuredHealthResult {
  data: HealthCheckResponse;
  roundTripMs: number;
}

export async function fetchHealthCheck(): Promise<MeasuredHealthResult> {
  const start = performance.now();
  const response = await apiClient.get<HealthCheckResponse>("/health", {
    // Allow reading 503 degraded/unhealthy payloads cleanly.
    validateStatus: (status) => status === 200 || status === 503,
  });
  const roundTripMs = Math.round((performance.now() - start) * 100) / 100;
  return { data: response.data, roundTripMs };
}

export async function fetchSystemInfo(): Promise<PlatformInfoResponse> {
  const response = await apiClient.get<PlatformInfoResponse>("/system/info");
  return response.data;
}
