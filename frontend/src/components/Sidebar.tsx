import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  ChevronDown,
  ChevronRight,
  PanelLeftClose,
  PanelLeftOpen,
  Sparkles,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { NAV_ITEMS, type NavItemConfig } from "./CommandPalette";

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  pendingApprovals?: number;
  openAnomalies?: number;
}

const GROUPS: Array<NavItemConfig["group"]> = [
  "Workspace",
  "Intelligence",
  "Automation",
  "Management",
];

function getInitials(name?: string): string {
  if (!name) return "EA";
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? "")
    .join("");
}

export const Sidebar: React.FC<SidebarProps> = ({
  mobileOpen,
  onCloseMobile,
  collapsed,
  onToggleCollapse,
  pendingApprovals = 0,
  openAnomalies = 0,
}) => {
  const { user, hasPermission } = useAuth();
  const [closedGroups, setClosedGroups] = useState<Record<string, boolean>>({});

  const toggleGroup = (group: string) => {
    setClosedGroups((prev) => ({ ...prev, [group]: !prev[group] }));
  };

  const getBadge = (to: string): { count: number; tone: string } | null => {
    if (to === "/approvals" && pendingApprovals > 0) {
      return { count: pendingApprovals, tone: "bg-amber-500/15 text-amber-300 ring-amber-500/30" };
    }
    if (to === "/anomalies" && openAnomalies > 0) {
      return { count: openAnomalies, tone: "bg-rose-500/15 text-rose-300 ring-rose-500/30" };
    }
    return null;
  };

  const renderLink = ({ to, label, icon: Icon }: NavItemConfig) => {
    const badge = getBadge(to);
    return (
      <NavLink
        key={to}
        to={to}
        end={to === "/"}
        onClick={onCloseMobile}
        title={collapsed ? label : undefined}
        className={({ isActive }) =>
          `group relative flex items-center ${
            collapsed ? "justify-center px-2" : "gap-2.5 px-2.5"
          } rounded-lg py-1.5 text-[13px] font-medium transition ${
            isActive
              ? "bg-violet-500/[0.12] text-ink-primary ring-1 ring-inset ring-violet-500/25"
              : "text-ink-secondary hover:bg-white/[0.04] hover:text-ink-primary"
          }`
        }
      >
        {({ isActive }) => (
          <>
            {isActive && !collapsed && (
              <span
                className="absolute -left-2.5 top-1.5 bottom-1.5 w-[2px] rounded-full bg-violet-400"
                aria-hidden="true"
              />
            )}
            <Icon
              className={`h-4 w-4 shrink-0 transition ${
                isActive ? "text-violet-300" : "text-ink-muted group-hover:text-ink-secondary"
              }`}
            />
            {!collapsed && <span className="min-w-0 flex-1 truncate">{label}</span>}
            {!collapsed && badge && (
              <span
                className={`rounded-md px-1.5 py-0.5 font-mono text-[10px] font-medium ring-1 ring-inset ${badge.tone}`}
              >
                {badge.count}
              </span>
            )}
            {collapsed && badge && (
              <span
                className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-amber-400"
                aria-hidden="true"
              />
            )}
          </>
        )}
      </NavLink>
    );
  };

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/70 backdrop-blur-xs lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-line bg-surface-sidebar transition-all duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        } ${collapsed ? "lg:w-[68px]" : "w-64"}`}
      >
        {/* Brand row */}
        <div
          className={`flex h-14 shrink-0 items-center border-b border-line ${
            collapsed ? "justify-center px-2" : "justify-between px-4"
          }`}
        >
          <NavLink
            to="/"
            onClick={onCloseMobile}
            className="flex min-w-0 items-center gap-2.5"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-violet-500 to-violet-700 text-white shadow-sm ring-1 ring-inset ring-white/20">
              <Sparkles className="h-4 w-4" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <p className="truncate text-[13px] font-semibold tracking-tight text-ink-primary">
                  Enterprise AI
                </p>
                <p className="truncate text-[11px] text-ink-muted">
                  {user?.organization.name ?? "Intelligence Platform"}
                </p>
              </div>
            )}
          </NavLink>
          {!collapsed && (
            <button
              type="button"
              onClick={onToggleCollapse}
              className="hidden rounded-md p-1 text-ink-muted transition hover:bg-white/[0.06] hover:text-ink-primary lg:inline-flex"
              aria-label="Collapse sidebar"
              title="Collapse sidebar"
            >
              <PanelLeftClose className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Navigation sections */}
        <nav
          className="flex-1 space-y-4 overflow-y-auto px-2.5 py-4"
          aria-label="Main Navigation"
        >
          {GROUPS.map((group) => {
            const visibleItems = NAV_ITEMS.filter(
              (item) =>
                item.group === group &&
                (!item.permission || hasPermission(item.permission))
            );
            if (visibleItems.length === 0) return null;
            const isClosed = Boolean(closedGroups[group]) && !collapsed;

            return (
              <div key={group} className="space-y-1">
                {!collapsed ? (
                  <button
                    type="button"
                    onClick={() => toggleGroup(group)}
                    className="flex w-full items-center justify-between px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-muted transition hover:text-ink-secondary"
                    aria-expanded={!isClosed}
                  >
                    <span>{group}</span>
                    {isClosed ? (
                      <ChevronRight className="h-3 w-3" />
                    ) : (
                      <ChevronDown className="h-3 w-3" />
                    )}
                  </button>
                ) : (
                  <div className="mx-2 my-1 h-px bg-line-subtle" aria-hidden="true" />
                )}
                {!isClosed && (
                  <div className="space-y-0.5">{visibleItems.map(renderLink)}</div>
                )}
              </div>
            );
          })}
        </nav>

        {/* Bottom expand button (when collapsed) */}
        {collapsed && (
          <div className="hidden border-t border-line p-2 lg:flex lg:justify-center">
            <button
              type="button"
              onClick={onToggleCollapse}
              className="rounded-lg p-2 text-ink-muted transition hover:bg-white/[0.06] hover:text-ink-primary"
              aria-label="Expand sidebar"
              title="Expand sidebar"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* User profile footer */}
        <div className="border-t border-line p-2.5">
          <NavLink
            to="/profile"
            onClick={onCloseMobile}
            title={collapsed ? user?.full_name : undefined}
            className={`flex items-center rounded-xl border border-line-subtle bg-surface-elevated/70 p-2 transition hover:border-line hover:bg-surface-hover ${
              collapsed ? "justify-center" : "gap-2.5"
            }`}
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-500/15 text-[11px] font-semibold text-violet-300 ring-1 ring-inset ring-violet-500/25">
              {getInitials(user?.full_name)}
            </div>
            {!collapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-ink-primary">
                  {user?.full_name ?? "Workspace User"}
                </p>
                <p className="truncate text-[11px] text-ink-muted">
                  {user?.role_label ?? "Member"}
                </p>
              </div>
            )}
          </NavLink>
        </div>
      </aside>
    </>
  );
};
