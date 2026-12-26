import React, { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  Bot,
  Building2,
  CheckSquare,
  Cpu,
  FileText,
  Gauge,
  GitBranch,
  LogOut,
  MessageSquareText,
  Microscope,
  Scale,
  Search,
  Settings,
  ShieldCheck,
  UserCircle,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export interface NavItemConfig {
  to: string;
  label: string;
  group: "Workspace" | "Intelligence" | "Automation" | "Management";
  icon: React.FC<{ className?: string }>;
  permission?: string;
  keywords?: string;
}

export const NAV_ITEMS: NavItemConfig[] = [
  { to: "/", label: "Overview", group: "Workspace", icon: Activity, keywords: "dashboard home executive kpis" },
  { to: "/assistant", label: "AI Assistant", group: "Workspace", icon: Bot, permission: "conversations:read", keywords: "rag chat llm knowledge ask" },
  { to: "/documents", label: "Knowledge Intelligence", group: "Workspace", icon: FileText, permission: "documents:read", keywords: "upload files pdf docs vectors" },

  { to: "/models", label: "Predictive Analytics", group: "Intelligence", icon: Cpu, permission: "models:read", keywords: "ml forecast shap regression classification" },
  { to: "/customer-intelligence", label: "Customer Intelligence", group: "Intelligence", icon: MessageSquareText, permission: "analytics:read", keywords: "nlp tickets sentiment intent ner" },
  { to: "/anomalies", label: "Anomaly Detection", group: "Intelligence", icon: AlertOctagon, permission: "analytics:read", keywords: "alerts monitoring outliers nab" },
  { to: "/rca", label: "Root Cause Analysis", group: "Intelligence", icon: Microscope, permission: "analytics:read", keywords: "investigation causal statistics welch" },
  { to: "/decision", label: "Decision Intelligence", group: "Intelligence", icon: Scale, permission: "analytics:read", keywords: "optimize staffing linear programming scenarios" },

  { to: "/workflows", label: "AI Agents", group: "Automation", icon: GitBranch, permission: "workflows:read", keywords: "langgraph orchestration tools autonomous" },
  { to: "/approvals", label: "Workflow Approvals", group: "Automation", icon: CheckSquare, permission: "workflows:read", keywords: "human in the loop hitl review queue" },

  { to: "/monitoring", label: "Model Monitoring", group: "Management", icon: Gauge, permission: "models:read", keywords: "mlops mlflow drift latency governance" },
  { to: "/admin/users", label: "Administration", group: "Management", icon: Users, permission: "users:read", keywords: "users roles rbac invite members" },
  { to: "/admin/organization", label: "Organization", group: "Management", icon: Building2, permission: "org:read", keywords: "tenant settings workspace" },
  { to: "/audit-logs", label: "Audit Logs", group: "Management", icon: ShieldCheck, permission: "audit:read", keywords: "security compliance logs trail" },
  { to: "/profile", label: "User Profile", group: "Management", icon: UserCircle, keywords: "account password sessions" },
  { to: "/settings", label: "Settings", group: "Management", icon: Settings, keywords: "environment api config" },
];

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({ open, onClose }) => {
  const navigate = useNavigate();
  const { hasPermission, logout } = useAuth();
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const items = useMemo(() => {
    const q = query.trim().toLowerCase();
    const accessible = NAV_ITEMS.filter(
      (i) => !i.permission || hasPermission(i.permission)
    );
    const navMatches = accessible.filter(
      (i) =>
        !q ||
        i.label.toLowerCase().includes(q) ||
        i.group.toLowerCase().includes(q) ||
        (i.keywords ?? "").toLowerCase().includes(q)
    );

    const entries: Array<{
      id: string;
      label: string;
      group: string;
      icon: React.FC<{ className?: string }>;
      run: () => void;
    }> = navMatches.map((m) => ({
      id: m.to,
      label: m.label,
      group: m.group,
      icon: m.icon,
      run: () => navigate(m.to),
    }));

    if (!q || "sign out logout exit".includes(q)) {
      entries.push({
        id: "__logout",
        label: "Sign out",
        group: "Account",
        icon: LogOut,
        run: () => void logout(false),
      });
    }

    return entries;
  }, [query, hasPermission, navigate, logout]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setActiveIndex(0);
      window.setTimeout(() => inputRef.current?.focus(), 10);
    }
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIndex((prev) => (items.length ? (prev + 1) % items.length : 0));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIndex((prev) => (items.length ? (prev - 1 + items.length) % items.length : 0));
      } else if (e.key === "Enter" && items[activeIndex]) {
        e.preventDefault();
        items[activeIndex].run();
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, items, activeIndex, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[80] flex items-start justify-center bg-black/70 px-4 pt-[12vh] backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-xl overflow-hidden rounded-2xl border border-line-strong bg-surface-elevated shadow-floating eip-page-enter">
        <div className="flex items-center gap-3 border-b border-line px-4 py-3.5">
          <Search className="h-4 w-4 shrink-0 text-ink-muted" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to a module, page, or action…"
            className="flex-1 bg-transparent text-sm text-ink-primary placeholder:text-ink-muted focus:outline-none"
          />
          <kbd className="rounded border border-line bg-surface-secondary px-1.5 py-0.5 font-mono text-[10px] text-ink-muted">
            ESC
          </kbd>
        </div>

        <div className="max-h-80 overflow-y-auto p-2">
          {items.length === 0 ? (
            <p className="py-8 text-center text-xs text-ink-muted">
              No matching commands found.
            </p>
          ) : (
            items.map((item, idx) => {
              const Icon = item.icon;
              const selected = idx === activeIndex;
              return (
                <button
                  key={item.id}
                  type="button"
                  onMouseEnter={() => setActiveIndex(idx)}
                  onClick={() => {
                    item.run();
                    onClose();
                  }}
                  className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition ${
                    selected
                      ? "bg-violet-500/15 text-ink-primary"
                      : "text-ink-secondary hover:bg-white/[0.04]"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon
                      className={`h-4 w-4 ${selected ? "text-violet-300" : "text-ink-muted"}`}
                    />
                    <span className="font-medium">{item.label}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] text-ink-muted">{item.group}</span>
                    {selected && <ArrowRight className="h-3.5 w-3.5 text-violet-400" />}
                  </div>
                </button>
              );
            })
          )}
        </div>

        <div className="flex items-center justify-between border-t border-line bg-surface-secondary/60 px-4 py-2 text-[11px] text-ink-muted">
          <div className="flex items-center gap-3">
            <span>
              <kbd className="rounded border border-line px-1 font-mono text-[10px]">↑↓</kbd>{" "}
              navigate
            </span>
            <span>
              <kbd className="rounded border border-line px-1 font-mono text-[10px]">↵</kbd> open
            </span>
          </div>
          <span>Enterprise Intelligence</span>
        </div>
      </div>
    </div>
  );
};
