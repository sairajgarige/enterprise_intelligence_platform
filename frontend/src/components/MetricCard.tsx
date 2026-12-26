import React from "react";
import type { LucideIcon } from "lucide-react";

type MetricAccent = "violet" | "cyan" | "emerald" | "amber" | "coral" | "neutral";

interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  icon: LucideIcon;
  badge?: React.ReactNode;
  accent?: MetricAccent;
  footer?: React.ReactNode;
}

const ACCENT_ICON_BG: Record<MetricAccent, string> = {
  violet: "bg-violet-500/10 text-violet-300 ring-violet-500/20",
  cyan: "bg-cyan-500/10 text-cyan-300 ring-cyan-500/20",
  emerald: "bg-emerald-500/10 text-emerald-300 ring-emerald-500/20",
  amber: "bg-amber-500/10 text-amber-300 ring-amber-500/20",
  coral: "bg-rose-500/10 text-rose-300 ring-rose-500/20",
  neutral: "bg-white/[0.04] text-ink-secondary ring-white/[0.08]",
};

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  badge,
  accent = "neutral",
  footer,
}) => {
  return (
    <div className="group relative overflow-hidden rounded-xl border border-line bg-surface-card p-5 shadow-panel transition hover:border-line-strong hover:bg-[#1B1B23]">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ring-1 ring-inset ${ACCENT_ICON_BG[accent]}`}
          >
            <Icon className="h-4 w-4" />
          </div>
          <span className="truncate text-xs font-medium text-ink-secondary">{title}</span>
        </div>
        {badge}
      </div>

      <div className="mt-4">
        <p className="text-[28px] font-semibold leading-none tracking-tight text-ink-primary tabular-nums">
          {value}
        </p>
        {subtitle && (
          <p className="mt-2 truncate text-xs text-ink-muted">{subtitle}</p>
        )}
      </div>

      {footer && <div className="mt-3 border-t border-line-subtle pt-3">{footer}</div>}
    </div>
  );
};
