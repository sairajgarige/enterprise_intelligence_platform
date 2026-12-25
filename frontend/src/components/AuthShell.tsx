import React from "react";
import { Layers, ShieldCheck } from "lucide-react";

interface AuthShellProps {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}

export const AuthShell: React.FC<AuthShellProps> = ({ title, subtitle, children }) => {
  return (
    <div className="grid min-h-screen bg-slate-50 lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-slate-950 p-10 text-slate-100 lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600">
            <Layers className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight text-white">
              Enterprise Intelligence Platform
            </p>
            <p className="text-xs text-slate-400">Autonomous AI &amp; Decision Intelligence</p>
          </div>
        </div>

        <div className="max-w-md space-y-4">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3 py-1 text-xs font-medium text-indigo-300">
            <ShieldCheck className="h-3.5 w-3.5" />
            Tenant-Isolated Enterprise Security
          </div>
          <h2 className="text-3xl font-semibold leading-tight tracking-tight text-white">
            Governed access for enterprise AI, ML, and analytics teams.
          </h2>
          <p className="text-sm leading-relaxed text-slate-400">
            Argon2id password hashing, rotating refresh tokens with reuse detection, granular RBAC
            permissions, and complete audit traceability across every organization.
          </p>
        </div>

        <p className="text-xs text-slate-500">
          Phase 2 Security Foundation • Backend-enforced authorization
        </p>
      </div>

      <div className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <Layers className="h-5 w-5" />
            </div>
            <span className="text-sm font-semibold text-slate-900">
              Enterprise Intelligence Platform
            </span>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
          <p className="mt-1.5 text-sm text-slate-600">{subtitle}</p>

          <div className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
};
