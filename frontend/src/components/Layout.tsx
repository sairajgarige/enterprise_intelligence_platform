import React, { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { ArrowLeftRight } from "lucide-react";
import { apiClient } from "../api/client";
import { fetchDemoAccounts, type DemoAccountsResponse } from "../api/demo";
import { fetchHealthCheck } from "../api/health";
import { useAuth } from "../context/AuthContext";
import { CommandPalette } from "./CommandPalette";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";

export const Layout: React.FC = () => {
  const { user, login } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<string>("not_configured");
  const [pendingApprovals, setPendingApprovals] = useState<number>(0);
  const [openAnomalies, setOpenAnomalies] = useState<number>(0);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccountsResponse | null>(null);
  const [switchingRole, setSwitchingRole] = useState(false);

  const isDemoOrg = user?.organization.slug === "nexora-demo";

  useEffect(() => {
    if (!isDemoOrg) {
      setDemoAccounts(null);
      return;
    }
    fetchDemoAccounts()
      .then((res) => {
        if (res.enabled) setDemoAccounts(res);
      })
      .catch(() => {});
  }, [isDemoOrg]);

  useEffect(() => {
    let active = true;
    Promise.allSettled([
      fetchHealthCheck(),
      apiClient.get<{ open_anomalies?: number }>("/decision/kpis"),
      apiClient.get<Array<{ output_data?: { approval_status?: string } }>>("/agents/workflows"),
    ]).then(([healthRes, kpiRes, wfRes]) => {
      if (!active) return;
      if (healthRes.status === "fulfilled") {
        setApiStatus(healthRes.value.data.status);
      } else {
        setApiStatus("unreachable");
      }
      if (kpiRes.status === "fulfilled") {
        setOpenAnomalies(kpiRes.value.data.open_anomalies ?? 0);
      }
      if (wfRes.status === "fulfilled") {
        const pending = wfRes.value.data.filter(
          (w) => w.output_data?.approval_status === "pending"
        ).length;
        setPendingApprovals(pending);
      }
    });
    return () => {
      active = false;
    };
  }, [location.pathname, user?.role]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleSwitchDemoRole = async (email: string) => {
    if (!demoAccounts?.demo_password || email === user?.email) return;
    setSwitchingRole(true);
    try {
      await login({ email, password: demoAccounts.demo_password });
      navigate("/", { replace: true });
    } finally {
      setSwitchingRole(false);
    }
  };

  const isAssistant = location.pathname.startsWith("/assistant");

  return (
    <div className="flex h-full bg-surface-canvas text-ink-primary">
      <Sidebar
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((v) => !v)}
        pendingApprovals={pendingApprovals}
        openAnomalies={openAnomalies}
      />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Header
          onOpenMobileMenu={() => setMobileOpen(true)}
          onOpenCommandPalette={() => setCommandOpen(true)}
          apiStatus={apiStatus}
          pendingApprovals={pendingApprovals}
          openAnomalies={openAnomalies}
        />

        {isDemoOrg && demoAccounts?.enabled && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-amber-500/20 bg-amber-500/[0.06] px-4 py-1.5 text-[11px] text-amber-200 sm:px-6">
            <div className="flex items-center gap-2">
              <span className="rounded bg-amber-500/20 px-1.5 py-0.5 font-semibold uppercase tracking-wider text-amber-200">
                DEMO DATA
              </span>
              <span className="truncate">
                Nexora Technologies Pvt. Ltd. — Fictional demo company (RBAC enforced via real JWT auth)
              </span>
            </div>
            <label className="inline-flex items-center gap-1.5 text-amber-100">
              <ArrowLeftRight className="h-3 w-3 text-amber-300" />
              <span className="hidden sm:inline">Switch Role:</span>
              <select
                value={user?.email ?? ""}
                disabled={switchingRole}
                onChange={(e) => void handleSwitchDemoRole(e.target.value)}
                className="rounded-md border border-amber-500/30 bg-surface-canvas px-2 py-0.5 text-[11px] font-medium text-ink-primary focus:outline-none"
              >
                {demoAccounts.accounts.map((a) => (
                  <option key={a.email} value={a.email}>
                    {a.role_label} ({a.full_name.split(" ")[0]})
                  </option>
                ))}
              </select>
            </label>
          </div>
        )}

        <main
          className={`flex-1 overflow-y-auto ${
            isAssistant ? "p-3 sm:p-4" : "px-4 py-6 sm:px-6 lg:px-8"
          }`}
        >
          <div
            key={`${location.pathname}-${user?.role}`}
            className={`mx-auto eip-page-enter ${isAssistant ? "h-full max-w-[1600px]" : "max-w-[1400px]"}`}
          >
            <Outlet />
          </div>
        </main>
      </div>
      <CommandPalette open={commandOpen} onClose={() => setCommandOpen(false)} />
    </div>
  );
};
