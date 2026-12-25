export type DependencyState = "up" | "down" | "not_configured";

export interface DependencyStatus {
  status: DependencyState;
  latency_ms: number | null;
  backend: string | null;
  detail: string | null;
}

export interface HealthCheckResponse {
  status: "healthy" | "degraded" | "unhealthy";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  dependencies: Record<string, DependencyStatus>;
}

export interface PlatformInfoResponse {
  name: string;
  version: string;
  environment: string;
  api_version: string;
  database_backend: string;
  registered_tables: string[];
  implemented_phase: number;
  modules_status: Record<string, string>;
}

export interface HealthProbeSample {
  timestamp: string;
  apiLatencyMs: number;
  dbLatencyMs: number | null;
  status: HealthCheckResponse["status"] | "unreachable";
}
