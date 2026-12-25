import React from "react";

interface StatusBadgeProps {
  status: string;
}

const STYLE_MAP: Record<string, string> = {
  healthy: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  success: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  accepted: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  up: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  critical: "bg-rose-100 text-rose-800 ring-rose-700/30",
  open: "bg-rose-50 text-rose-700 ring-rose-600/20",
  acknowledged: "bg-amber-50 text-amber-700 ring-amber-600/20",
  investigating: "bg-blue-50 text-blue-700 ring-blue-600/20",
  resolved: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  false_positive: "bg-slate-100 text-slate-600 ring-slate-500/20",
  low: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  medium: "bg-amber-50 text-amber-700 ring-amber-600/20",
  high: "bg-rose-50 text-rose-700 ring-rose-600/20",
  ready: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  indexed: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  configured: "bg-blue-50 text-blue-700 ring-blue-600/20",
  processing: "bg-blue-50 text-blue-700 ring-blue-600/20",
  uploaded: "bg-indigo-50 text-indigo-700 ring-indigo-600/20",
  partial: "bg-amber-50 text-amber-700 ring-amber-600/20",
  degraded: "bg-amber-50 text-amber-700 ring-amber-600/20",
  pending: "bg-amber-50 text-amber-700 ring-amber-600/20",
  not_configured: "bg-slate-100 text-slate-600 ring-slate-500/20",
  revoked: "bg-slate-100 text-slate-600 ring-slate-500/20",
  expired: "bg-slate-100 text-slate-600 ring-slate-500/20",
  planned: "bg-indigo-50 text-indigo-700 ring-indigo-600/20",
  unhealthy: "bg-rose-50 text-rose-700 ring-rose-600/20",
  failed: "bg-rose-50 text-rose-700 ring-rose-600/20",
  failure: "bg-rose-50 text-rose-700 ring-rose-600/20",
  denied: "bg-rose-50 text-rose-700 ring-rose-600/20",
  down: "bg-rose-50 text-rose-700 ring-rose-600/20",
  unreachable: "bg-rose-50 text-rose-700 ring-rose-600/20",
};

const DOT_MAP: Record<string, string> = {
  healthy: "bg-emerald-500",
  success: "bg-emerald-500",
  accepted: "bg-emerald-500",
  up: "bg-emerald-500",
  critical: "bg-rose-700",
  open: "bg-rose-500",
  acknowledged: "bg-amber-500",
  investigating: "bg-blue-500",
  resolved: "bg-emerald-500",
  false_positive: "bg-slate-400",
  low: "bg-emerald-500",
  medium: "bg-amber-500",
  high: "bg-rose-500",
  ready: "bg-emerald-500",
  indexed: "bg-emerald-500",
  configured: "bg-blue-500",
  processing: "bg-blue-500",
  uploaded: "bg-indigo-500",
  partial: "bg-amber-500",
  degraded: "bg-amber-500",
  pending: "bg-amber-500",
  not_configured: "bg-slate-400",
  revoked: "bg-slate-400",
  expired: "bg-slate-400",
  planned: "bg-indigo-500",
  unhealthy: "bg-rose-500",
  failed: "bg-rose-500",
  failure: "bg-rose-500",
  denied: "bg-rose-500",
  down: "bg-rose-500",
  unreachable: "bg-rose-500",
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const key = status.toLowerCase();
  const classes = STYLE_MAP[key] ?? "bg-slate-100 text-slate-700 ring-slate-500/20";
  const dot = DOT_MAP[key] ?? "bg-slate-400";
  const label = status.replace(/_/g, " ");

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ring-1 ring-inset ${classes}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </span>
  );
};
