import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  Bot,
  Building2,
  CheckSquare,
  Cpu,
  FileText,
  Gauge,
  GitBranch,
  Layers,
  MessageSquareText,
  Microscope,
  Scale,
  Settings,
  ShieldCheck,
  UserCircle,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface NavItem {
  to: string;
  label: string;
  icon: React.FC<{ className?: string }>;
  permission?: string;
}

const CORE_ITEMS: NavItem[] = [
  { to: "/", label: "Overview Dashboard", icon: Activity },
  { to: "/assistant", label: "AI Assistant", icon: Bot, permission: "conversations:read" },
  { to: "/documents", label: "Knowledge Intelligence", icon: FileText, permission: "documents:read" },
  { to: "/models", label: "Predictive Analytics", icon: Cpu, permission: "models:read" },
  { to: "/customer-intelligence", label: "Customer Intelligence", icon: MessageSquareText, permission: "analytics:read" },
  { to: "/anomalies", label: "Anomaly Detection", icon: AlertOctagon, permission: "analytics:read" },
];

const ORCHESTRATION_ITEMS: NavItem[] = [
  { to: "/workflows", label: "AI Agents", icon: GitBranch, permission: "workflows:read" },
  { to: "/approvals", label: "Workflow Approvals", icon: CheckSquare, permission: "workflows:read" },
  { to: "/rca", label: "Root Cause Analysis", icon: Microscope, permission: "analytics:read" },
  { to: "/decision", label: "Decision Intelligence", icon: Scale, permission: "analytics:read" },
  { to: "/monitoring", label: "Model Monitoring", icon: Gauge, permission: "models:read" },
];

const ADMIN_ITEMS: NavItem[] = [
  { to: "/admin/users", label: "Administration", icon: Users, permission: "users:read" },
  { to: "/admin/organization", label: "Organization", icon: Building2, permission: "org:read" },
  { to: "/audit-logs", label: "Audit Logs", icon: ShieldCheck, permission: "audit:read" },
  { to: "/profile", label: "User Profile", icon: UserCircle },
  { to: "/settings", label: "Platform Settings", icon: Settings },
];

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ mobileOpen, onCloseMobile }) => {
  const { user, hasPermission } = useAuth();

  const renderLink = ({ to, label, icon: Icon }: NavItem) => (
    <NavLink
      key={to}
      to={to}
      end={to === "/"}
      onClick={onCloseMobile}
      className={({ isActive }) =>
        `flex items-center gap-2.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
          isActive
            ? "bg-indigo-600/20 text-indigo-300 ring-1 ring-inset ring-indigo-500/30"
            : "text-slate-300 hover:bg-slate-900 hover:text-white"
        }`
      }
    >
      <Icon className="h-4 w-4 shrink-0" />
      <span className="truncate">{label}</span>
    </NavLink>
  );

  const visible = (items: NavItem[]) =>
    items.filter((item) => !item.permission || hasPermission(item.permission));

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-slate-950 text-slate-100 transition-transform lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center gap-3 border-b border-slate-800 px-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
            <Layers className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold tracking-tight text-white">
              Enterprise AI
            </p>
            <p className="truncate text-xs text-slate-400">
              {user?.organization.name ?? "Intelligence Platform"}
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto px-3 py-3" aria-label="Main Navigation">
          <div className="space-y-0.5">
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Intelligence
            </p>
            {visible(CORE_ITEMS).map(renderLink)}
          </div>

          <div className="space-y-0.5">
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Autonomous Ops
            </p>
            {visible(ORCHESTRATION_ITEMS).map(renderLink)}
          </div>

          <div className="space-y-0.5">
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Governance
            </p>
            {visible(ADMIN_ITEMS).map(renderLink)}
          </div>
        </nav>

        <div className="border-t border-slate-800 p-4">
          <div className="rounded-lg bg-slate-900 p-3">
            <p className="truncate text-xs font-medium text-slate-200">{user?.full_name}</p>
            <p className="truncate text-[11px] text-indigo-300">{user?.role_label}</p>
          </div>
        </div>
      </aside>
    </>
  );
};
