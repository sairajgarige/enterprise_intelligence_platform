import type { LucideIcon } from "lucide-react";

export interface TabOption<T extends string> {
  id: T;
  label: string;
  icon?: LucideIcon;
  badge?: number | string;
}

interface TabsProps<T extends string> {
  options: TabOption<T>[];
  value: T;
  onChange: (value: T) => void;
  variant?: "underline" | "pills";
}

export function Tabs<T extends string>({
  options,
  value,
  onChange,
  variant = "underline",
}: TabsProps<T>) {
  if (variant === "pills") {
    return (
      <div
        role="tablist"
        className="inline-flex flex-wrap items-center gap-1 rounded-xl border border-line bg-surface-secondary p-1"
      >
        {options.map(({ id, label, icon: Icon, badge }) => {
          const active = value === id;
          return (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => onChange(id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                active
                  ? "bg-surface-card text-ink-primary shadow-sm ring-1 ring-inset ring-white/10"
                  : "text-ink-secondary hover:text-ink-primary"
              }`}
            >
              {Icon && <Icon className={`h-3.5 w-3.5 ${active ? "text-violet-400" : ""}`} />}
              <span>{label}</span>
              {badge !== undefined && (
                <span className="rounded bg-white/[0.06] px-1.5 py-0.5 font-mono text-[10px] text-ink-secondary">
                  {badge}
                </span>
              )}
            </button>
          );
        })}
      </div>
    );
  }

  return (
    <div
      role="tablist"
      className="flex flex-wrap items-center gap-1 border-b border-line"
    >
      {options.map(({ id, label, icon: Icon, badge }) => {
        const active = value === id;
        return (
          <button
            key={id}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(id)}
            className={`relative inline-flex items-center gap-2 px-3.5 py-2.5 text-sm font-medium transition ${
              active
                ? "text-ink-primary"
                : "text-ink-secondary hover:text-ink-primary"
            }`}
          >
            {Icon && <Icon className={`h-4 w-4 ${active ? "text-violet-400" : "text-ink-muted"}`} />}
            <span>{label}</span>
            {badge !== undefined && (
              <span
                className={`rounded-md px-1.5 py-0.5 font-mono text-[10px] ${
                  active
                    ? "bg-violet-500/20 text-violet-300"
                    : "bg-white/[0.05] text-ink-muted"
                }`}
              >
                {badge}
              </span>
            )}
            {active && (
              <span className="absolute inset-x-1 bottom-0 h-[2px] rounded-full bg-violet-500" />
            )}
          </button>
        );
      })}
    </div>
  );
}
