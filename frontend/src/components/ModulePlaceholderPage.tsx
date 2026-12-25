import React from "react";
import type { LucideIcon } from "lucide-react";
import { StatusBadge } from "./StatusBadge";

interface ModulePlaceholderPageProps {
  title: string;
  description: string;
  icon: LucideIcon;
  modulePath: string;
  plannedCapabilities: string[];
  databaseTables: string[];
}

export const ModulePlaceholderPage: React.FC<ModulePlaceholderPageProps> = ({
  title,
  description,
  icon: Icon,
  modulePath,
  plannedCapabilities,
  databaseTables,
}) => {
  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
              <p className="mt-1 max-w-2xl text-sm text-slate-600">{description}</p>
            </div>
          </div>
          <StatusBadge status="planned" />
        </div>

        <div className="mt-6 grid gap-6 border-t border-slate-100 pt-6 md:grid-cols-2">
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Planned Capabilities
            </h3>
            <ul className="mt-3 space-y-2 text-sm text-slate-700">
              {plannedCapabilities.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-indigo-500" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-4">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Backend Module Location
              </h3>
              <code className="mt-2 inline-block rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-800">
                {modulePath}
              </code>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Provisioned Database Tables (Phase 1)
              </h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {databaseTables.map((table) => (
                  <span
                    key={table}
                    className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 font-mono text-xs text-slate-700"
                  >
                    {table}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 p-8 text-center">
        <p className="text-sm font-medium text-slate-700">
          No synthetic or placeholder AI data is displayed here.
        </p>
        <p className="mt-1 text-xs text-slate-500">
          This workspace will activate once its backing ML/AI pipeline is implemented in a subsequent phase.
        </p>
      </div>
    </div>
  );
};
