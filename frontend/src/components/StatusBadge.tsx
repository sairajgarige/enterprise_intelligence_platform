import React from "react";

interface StatusBadgeProps {
  status: string;
}

const STYLE_MAP: Record<string, string> = {
  healthy: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  success: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  accepted: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  approved: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  up: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  resolved: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  low: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  ready: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  indexed: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",
  completed: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/25",

  critical: "bg-rose-500/15 text-rose-300 ring-rose-500/35",
  open: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  high: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  unhealthy: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  failed: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  failure: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  denied: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  rejected: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  down: "bg-rose-500/12 text-rose-300 ring-rose-500/25",
  unreachable: "bg-rose-500/12 text-rose-300 ring-rose-500/25",

  acknowledged: "bg-amber-500/12 text-amber-300 ring-amber-500/25",
  medium: "bg-amber-500/12 text-amber-300 ring-amber-500/25",
  partial: "bg-amber-500/12 text-amber-300 ring-amber-500/25",
  degraded: "bg-amber-500/12 text-amber-300 ring-amber-500/25",
  pending: "bg-amber-500/12 text-amber-300 ring-amber-500/25",
  warning: "bg-amber-500/12 text-amber-300 ring-amber-500/25",

  investigating: "bg-cyan-500/12 text-cyan-300 ring-cyan-500/25",
  configured: "bg-cyan-500/12 text-cyan-300 ring-cyan-500/25",
  processing: "bg-cyan-500/12 text-cyan-300 ring-cyan-500/25",
  running: "bg-cyan-500/12 text-cyan-300 ring-cyan-500/25",

  uploaded: "bg-violet-500/12 text-violet-300 ring-violet-500/25",
  planned: "bg-violet-500/12 text-violet-300 ring-violet-500/25",

  false_positive: "bg-zinc-500/12 text-zinc-400 ring-zinc-500/25",
  not_configured: "bg-zinc-500/12 text-zinc-400 ring-zinc-500/25",
  revoked: "bg-zinc-500/12 text-zinc-400 ring-zinc-500/25",
  expired: "bg-zinc-500/12 text-zinc-400 ring-zinc-500/25",
};

const DOT_MAP: Record<string, string> = {
  healthy: "bg-emerald-400",
  success: "bg-emerald-400",
  accepted: "bg-emerald-400",
  approved: "bg-emerald-400",
  up: "bg-emerald-400",
  resolved: "bg-emerald-400",
  low: "bg-emerald-400",
  ready: "bg-emerald-400",
  indexed: "bg-emerald-400",
  completed: "bg-emerald-400",

  critical: "bg-rose-400",
  open: "bg-rose-400",
  high: "bg-rose-400",
  unhealthy: "bg-rose-400",
  failed: "bg-rose-400",
  failure: "bg-rose-400",
  denied: "bg-rose-400",
  rejected: "bg-rose-400",
  down: "bg-rose-400",
  unreachable: "bg-rose-400",

  acknowledged: "bg-amber-400",
  medium: "bg-amber-400",
  partial: "bg-amber-400",
  degraded: "bg-amber-400",
  pending: "bg-amber-400",
  warning: "bg-amber-400",

  investigating: "bg-cyan-400",
  configured: "bg-cyan-400",
  processing: "bg-cyan-400",
  running: "bg-cyan-400",

  uploaded: "bg-violet-400",
  planned: "bg-violet-400",

  false_positive: "bg-zinc-400",
  not_configured: "bg-zinc-400",
  revoked: "bg-zinc-400",
  expired: "bg-zinc-400",
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const key = status.toLowerCase();
  const classes = STYLE_MAP[key] ?? "bg-zinc-500/12 text-zinc-300 ring-zinc-500/25";
  const dot = DOT_MAP[key] ?? "bg-zinc-400";
  const label = status.replace(/_/g, " ");

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium capitalize ring-1 ring-inset ${classes}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </span>
  );
};
