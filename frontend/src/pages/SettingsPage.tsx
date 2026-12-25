import React, { useEffect, useState } from "react";
import { API_ROOT_URL } from "../api/client";
import { fetchSystemInfo } from "../api/health";
import type { PlatformInfoResponse } from "../types/api";

export const SettingsPage: React.FC = () => {
  const [info, setInfo] = useState<PlatformInfoResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchSystemInfo()
      .then(setInfo)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Unable to load system info.")
      );
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          Platform Settings &amp; Environment
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Read-only runtime configuration. Secrets and credentials are never exposed to the client.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          {error}
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <dl className="divide-y divide-slate-100">
          <div className="grid grid-cols-1 gap-1 px-6 py-4 sm:grid-cols-3">
            <dt className="text-sm font-medium text-slate-500">API Base Endpoint</dt>
            <dd className="font-mono text-sm text-slate-900 sm:col-span-2">{API_ROOT_URL}</dd>
          </div>
          <div className="grid grid-cols-1 gap-1 px-6 py-4 sm:grid-cols-3">
            <dt className="text-sm font-medium text-slate-500">Platform Name</dt>
            <dd className="text-sm text-slate-900 sm:col-span-2">{info?.name ?? "—"}</dd>
          </div>
          <div className="grid grid-cols-1 gap-1 px-6 py-4 sm:grid-cols-3">
            <dt className="text-sm font-medium text-slate-500">Version</dt>
            <dd className="text-sm text-slate-900 sm:col-span-2">{info?.version ?? "—"}</dd>
          </div>
          <div className="grid grid-cols-1 gap-1 px-6 py-4 sm:grid-cols-3">
            <dt className="text-sm font-medium text-slate-500">Environment</dt>
            <dd className="text-sm capitalize text-slate-900 sm:col-span-2">
              {info?.environment ?? "—"}
            </dd>
          </div>
          <div className="grid grid-cols-1 gap-1 px-6 py-4 sm:grid-cols-3">
            <dt className="text-sm font-medium text-slate-500">Database Backend</dt>
            <dd className="font-mono text-sm text-slate-900 sm:col-span-2">
              {info?.database_backend ?? "—"}
            </dd>
          </div>
        </dl>
      </div>
    </div>
  );
};
