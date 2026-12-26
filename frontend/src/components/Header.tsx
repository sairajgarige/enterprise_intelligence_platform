import React, { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Bell,
  Building2,
  ChevronRight,
  LogOut,
  Menu,
  Search,
  Settings,
  UserCircle,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { NAV_ITEMS } from "./CommandPalette";
import { StatusBadge } from "./StatusBadge";

interface HeaderProps {
  onOpenMobileMenu: () => void;
  onOpenCommandPalette: () => void;
  apiStatus: string;
  pendingApprovals?: number;
  openAnomalies?: number;
}

function getInitials(name?: string): string {
  if (!name) return "EA";
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? "")
    .join("");
}

export const Header: React.FC<HeaderProps> = ({
  onOpenMobileMenu,
  onOpenCommandPalette,
  apiStatus,
  pendingApprovals = 0,
  openAnomalies = 0,
}) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const notifRef = useRef<HTMLDivElement>(null);
  const profileRef = useRef<HTMLDivElement>(null);

  const currentNav = NAV_ITEMS.find((n) =>
    n.to === "/" ? location.pathname === "/" : location.pathname.startsWith(n.to)
  );
  const totalAlerts = pendingApprovals + openAnomalies;

  useEffect(() => {
    const onClickOutside = (e: MouseEvent) => {
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) {
        setNotifOpen(false);
      }
      if (profileRef.current && !profileRef.current.contains(e.target as Node)) {
        setProfileOpen(false);
      }
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  return (
    <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center justify-between gap-4 border-b border-line bg-surface-canvas/85 px-4 backdrop-blur-md sm:px-6">
      {/* Left: mobile menu + breadcrumb */}
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-lg p-1.5 text-ink-secondary hover:bg-white/[0.06] hover:text-ink-primary lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1.5 text-xs">
          <span className="hidden text-ink-muted sm:inline">
            {currentNav?.group ?? "Platform"}
          </span>
          <ChevronRight className="hidden h-3.5 w-3.5 text-ink-muted/60 sm:inline" />
          <span className="truncate font-medium text-ink-primary">
            {currentNav?.label ?? "Overview"}
          </span>
        </nav>
      </div>

      {/* Right: search / command palette + status + org + notifications + profile */}
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onOpenCommandPalette}
          className="hidden items-center gap-2 rounded-lg border border-line bg-surface-secondary px-2.5 py-1.5 text-xs text-ink-muted transition hover:border-line-strong hover:text-ink-secondary md:flex md:w-56 lg:w-64"
          aria-label="Open command palette"
        >
          <Search className="h-3.5 w-3.5 shrink-0" />
          <span className="flex-1 text-left">Search or jump…</span>
          <kbd className="rounded border border-line bg-surface-elevated px-1.5 py-0.5 font-mono text-[10px] text-ink-muted">
            ⌘K
          </kbd>
        </button>

        <button
          type="button"
          onClick={onOpenCommandPalette}
          className="rounded-lg p-2 text-ink-secondary hover:bg-white/[0.06] hover:text-ink-primary md:hidden"
          aria-label="Search"
        >
          <Search className="h-4 w-4" />
        </button>

        <div className="hidden xl:block">
          <StatusBadge status={apiStatus} />
        </div>

        {user && (
          <Link
            to="/admin/organization"
            className="hidden items-center gap-1.5 rounded-lg border border-line bg-surface-secondary px-2.5 py-1.5 text-xs text-ink-secondary transition hover:border-line-strong hover:text-ink-primary sm:flex"
            title="Current organization"
          >
            <Building2 className="h-3.5 w-3.5 text-ink-muted" />
            <span className="max-w-[120px] truncate font-medium">
              {user.organization.name}
            </span>
          </Link>
        )}

        {/* Notifications dropdown */}
        <div className="relative" ref={notifRef}>
          <button
            type="button"
            onClick={() => setNotifOpen((v) => !v)}
            className="relative rounded-lg p-2 text-ink-secondary transition hover:bg-white/[0.06] hover:text-ink-primary"
            aria-label="Notifications"
          >
            <Bell className="h-4 w-4" />
            {totalAlerts > 0 && (
              <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-violet-400 ring-2 ring-surface-canvas" />
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 mt-2 w-72 overflow-hidden rounded-xl border border-line-strong bg-surface-elevated shadow-floating eip-page-enter">
              <div className="flex items-center justify-between border-b border-line px-4 py-2.5">
                <span className="text-xs font-semibold text-ink-primary">Workspace Alerts</span>
                <StatusBadge status={apiStatus} />
              </div>
              <div className="divide-y divide-line-subtle text-xs">
                {pendingApprovals > 0 ? (
                  <Link
                    to="/approvals"
                    onClick={() => setNotifOpen(false)}
                    className="block px-4 py-3 transition hover:bg-white/[0.04]"
                  >
                    <p className="font-medium text-amber-300">
                      {pendingApprovals} workflow approval{pendingApprovals > 1 ? "s" : ""} pending
                    </p>
                    <p className="mt-0.5 text-ink-muted">Review human-in-the-loop actions →</p>
                  </Link>
                ) : null}
                {openAnomalies > 0 ? (
                  <Link
                    to="/anomalies"
                    onClick={() => setNotifOpen(false)}
                    className="block px-4 py-3 transition hover:bg-white/[0.04]"
                  >
                    <p className="font-medium text-rose-300">
                      {openAnomalies} open anomaly alert{openAnomalies > 1 ? "s" : ""}
                    </p>
                    <p className="mt-0.5 text-ink-muted">Inspect operational deviations →</p>
                  </Link>
                ) : null}
                {totalAlerts === 0 && (
                  <p className="px-4 py-6 text-center text-ink-muted">
                    All caught up — no pending approvals or open alerts.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>

        {/* User profile dropdown */}
        {user && (
          <div className="relative" ref={profileRef}>
            <button
              type="button"
              onClick={() => setProfileOpen((v) => !v)}
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-line bg-violet-500/15 text-[11px] font-semibold text-violet-300 transition hover:border-violet-500/40"
              aria-label="User menu"
            >
              {getInitials(user.full_name)}
            </button>

            {profileOpen && (
              <div className="absolute right-0 mt-2 w-60 overflow-hidden rounded-xl border border-line-strong bg-surface-elevated shadow-floating eip-page-enter">
                <div className="border-b border-line px-4 py-3">
                  <p className="truncate text-xs font-semibold text-ink-primary">
                    {user.full_name}
                  </p>
                  <p className="truncate text-[11px] text-ink-muted">{user.email}</p>
                  <span className="mt-1.5 inline-block rounded-md bg-violet-500/15 px-2 py-0.5 text-[10px] font-medium text-violet-300">
                    {user.role_label}
                  </span>
                </div>
                <div className="p-1.5 text-xs">
                  <Link
                    to="/profile"
                    onClick={() => setProfileOpen(false)}
                    className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-ink-secondary transition hover:bg-white/[0.05] hover:text-ink-primary"
                  >
                    <UserCircle className="h-3.5 w-3.5" />
                    User Profile
                  </Link>
                  <Link
                    to="/settings"
                    onClick={() => setProfileOpen(false)}
                    className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-ink-secondary transition hover:bg-white/[0.05] hover:text-ink-primary"
                  >
                    <Settings className="h-3.5 w-3.5" />
                    Platform Settings
                  </Link>
                  <div className="my-1 h-px bg-line-subtle" />
                  <button
                    type="button"
                    onClick={() => {
                      setProfileOpen(false);
                      void logout(false);
                    }}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-rose-300 transition hover:bg-rose-500/10"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    Sign out
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </header>
  );
};
