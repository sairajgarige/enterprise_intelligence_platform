import React, { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import { fetchHealthCheck } from "../api/health";
import { Header } from "./Header";
import { Sidebar } from "./Sidebar";

export const Layout: React.FC = () => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<string>("not_configured");

  useEffect(() => {
    let active = true;
    fetchHealthCheck()
      .then(({ data }) => {
        if (active) setApiStatus(data.status);
      })
      .catch(() => {
        if (active) setApiStatus("unreachable");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="flex h-full bg-slate-50">
      <Sidebar mobileOpen={mobileOpen} onCloseMobile={() => setMobileOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Header
          onOpenMobileMenu={() => setMobileOpen(true)}
          apiStatus={apiStatus}
        />
        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
