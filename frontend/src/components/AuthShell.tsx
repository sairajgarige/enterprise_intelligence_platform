import React from "react";
import { Lock, ShieldCheck, Sparkles, Workflow } from "lucide-react";

interface AuthShellProps {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}

const CAPABILITIES = [
  {
    icon: Sparkles,
    title: "Grounded RAG & Agents",
    desc: "Hybrid retrieval with cross-encoder reranking and verified inline citations.",
  },
  {
    icon: Workflow,
    title: "Autonomous Orchestration",
    desc: "Stateful LangGraph workflows protected by human-in-the-loop approvals.",
  },
  {
    icon: Lock,
    title: "Tenant-Isolated Security",
    desc: "Argon2id hashing, rotating refresh tokens, and backend-enforced RBAC.",
  },
];

export const AuthShell: React.FC<AuthShellProps> = ({ title, subtitle, children }) => {
  return (
    <div className="grid min-h-screen bg-surface-canvas text-ink-primary lg:grid-cols-12">
      {/* Left atmospheric brand panel */}
      <div className="relative hidden flex-col justify-between overflow-hidden border-r border-line bg-surface-sidebar p-12 lg:col-span-6 lg:flex">
        <div
          className="pointer-events-none absolute inset-0 eip-subtle-grid opacity-60"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -top-32 -left-32 h-96 w-96 rounded-full bg-violet-600/15 blur-3xl"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -bottom-32 right-0 h-80 w-80 rounded-full bg-cyan-500/10 blur-3xl"
          aria-hidden="true"
        />

        <div className="relative flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-violet-700 text-white shadow-sm ring-1 ring-inset ring-white/20">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight text-ink-primary">
              Enterprise Intelligence
            </p>
            <p className="text-xs text-ink-muted">Autonomous AI &amp; Decision Platform</p>
          </div>
        </div>

        <div className="relative max-w-lg space-y-8">
          <div className="space-y-4">
            <div className="inline-flex items-center gap-2 rounded-full border border-violet-500/25 bg-violet-500/10 px-3 py-1 text-[11px] font-medium text-violet-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              Enterprise-Grade AI Control Plane
            </div>
            <h2 className="text-4xl font-semibold leading-[1.15] tracking-tight text-ink-primary">
              Intelligence, prediction, and autonomous action in one platform.
            </h2>
            <p className="text-sm leading-relaxed text-ink-secondary">
              Unified workspace for document intelligence, MLflow-governed forecasting,
              customer NLP analytics, anomaly detection, and auditable agent automation.
            </p>
          </div>

          <div className="space-y-3">
            {CAPABILITIES.map(({ icon: Icon, title: capTitle, desc }) => (
              <div
                key={capTitle}
                className="flex items-start gap-3.5 rounded-xl border border-line bg-surface-elevated/60 p-4 backdrop-blur-sm"
              >
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-500/10 text-violet-300 ring-1 ring-inset ring-violet-500/20">
                  <Icon className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-medium text-ink-primary">{capTitle}</p>
                  <p className="mt-0.5 text-xs leading-relaxed text-ink-muted">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <p className="relative text-xs text-ink-muted">
          Organization-isolated architecture • Every API request verified server-side
        </p>
      </div>

      {/* Right form panel */}
      <div className="flex items-center justify-center px-6 py-12 lg:col-span-6">
        <div className="w-full max-w-md eip-page-enter">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-violet-700 text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <p className="text-sm font-semibold text-ink-primary">Enterprise Intelligence</p>
              <p className="text-xs text-ink-muted">Autonomous AI Platform</p>
            </div>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-ink-primary">{title}</h1>
          <p className="mt-1.5 text-sm text-ink-secondary">{subtitle}</p>

          <div className="mt-6 rounded-2xl border border-line bg-surface-card p-6 shadow-panel sm:p-7">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
};
