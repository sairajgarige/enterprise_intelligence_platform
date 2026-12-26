import React, { useEffect, useState } from "react";
import { API_ROOT_URL } from "../api/client";
import { fetchSystemInfo } from "../api/health";
import { PageHeader } from "../components/ui";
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

  const rows = [
    { label: "API Base Endpoint", value: API_ROOT_URL, mono: true },
    { label: "Platform Name", value: info?.name ?? "—" },
    { label: "Version", value: info?.version ? `v${info.version}` : "—", mono: true },
    { label: "Environment", value: info?.environment ?? "—", capitalize: true },
    { label: "Database Backend", value: info?.database_backend ?? "—", mono: true },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Management • Runtime Configuration"
        title="Platform Settings"
        description="Read-only environment metadata. Secrets, tokens, and API credentials are never exposed to the client."
      />

      {error && <div className="eip-alert-warning">{error}</div>}

      <section className="eip-panel overflow-hidden">
        <dl className="divide-y divide-line-subtle">
          {rows.map((row) => (
            <div
              key={row.label}
              className="grid grid-cols-1 gap-1 px-6 py-4 sm:grid-cols-3"
            >
              <dt className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                {row.label}
              </dt>
              <dd
                className={`text-sm text-ink-primary sm:col-span-2 ${
                  row.mono ? "font-mono text-violet-300" : ""
                } ${row.capitalize ? "capitalize" : ""}`}
              >
                {row.value}
              </dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  );
};
