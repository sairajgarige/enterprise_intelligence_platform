import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "";
const apiV1Prefix = import.meta.env.VITE_API_V1_PREFIX ?? "/api/v1";

export const API_ROOT_URL = `${apiBaseUrl.replace(/\/$/, "")}${apiV1Prefix}`;

let inMemoryAccessToken: string | null = null;
let onSessionRefreshed: ((token: string) => void) | null = null;
let onSessionExpired: (() => void) | null = null;
let refreshPromise: Promise<string | null> | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function registerAuthHandlers(handlers: {
  onRefreshed: (token: string) => void;
  onExpired: () => void;
}): void {
  onSessionRefreshed = handlers.onRefreshed;
  onSessionExpired = handlers.onExpired;
}

export const apiClient = axios.create({
  baseURL: API_ROOT_URL,
  timeout: 10000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

const AUTH_BYPASS_PATHS = [
  "/auth/login",
  "/auth/register",
  "/auth/refresh",
  "/auth/password-reset/request",
  "/auth/password-reset/confirm",
];

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (inMemoryAccessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${inMemoryAccessToken}`;
  }
  return config;
});

async function attemptSilentRefresh(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = axios
      .post<{ access_token: string }>(
        `${API_ROOT_URL}/auth/refresh`,
        {},
        { withCredentials: true, timeout: 10000 }
      )
      .then((res) => {
        const nextToken = res.data.access_token;
        setAccessToken(nextToken);
        onSessionRefreshed?.(nextToken);
        return nextToken;
      })
      .catch(() => {
        setAccessToken(null);
        onSessionExpired?.();
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<{ error?: { message?: string; details?: unknown } }>) => {
    const config = error.config as RetryableConfig | undefined;
    const status = error.response?.status;
    const url = config?.url ?? "";
    const isAuthRoute = AUTH_BYPASS_PATHS.some((path) => url.includes(path));

    if (status === 401 && config && !config._retry && !isAuthRoute) {
      config._retry = true;
      const newToken = await attemptSilentRefresh();
      if (newToken) {
        config.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(config);
      }
    }

    if (!error.response) {
      return Promise.reject(
        new Error("Unable to reach the backend API service. Verify the server is running.")
      );
    }

    const apiError = error.response.data?.error;
    if (apiError?.message) {
      if (Array.isArray(apiError.details) && apiError.details.length > 0) {
        const firstDetail = apiError.details[0] as { message?: string; field?: string };
        if (firstDetail?.message) {
          return Promise.reject(new Error(`${apiError.message}: ${firstDetail.message}`));
        }
      }
      return Promise.reject(new Error(apiError.message));
    }

    return Promise.reject(error);
  }
);
