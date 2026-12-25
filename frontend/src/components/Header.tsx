import React from "react";
import { LogOut, Menu } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { StatusBadge } from "./StatusBadge";

interface HeaderProps {
  onOpenMobileMenu: () => void;
  apiStatus: string;
}

export const Header: React.FC<HeaderProps> = ({ onOpenMobileMenu, apiStatus }) => {
  const { user, logout } = useAuth();

  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div>
          <h1 className="text-sm font-semibold text-slate-900 sm:text-base">
            Enterprise Intelligence &amp; Autonomous AI Platform
          </h1>
          <p className="hidden text-xs text-slate-500 sm:block">
            {user ? `${user.organization.name} • ${user.role_label}` : "Secure enterprise AI workspace"}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <StatusBadge status={apiStatus} />
        {user && (
          <button
            type="button"
            onClick={() => void logout(false)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Sign out</span>
          </button>
        )}
      </div>
    </header>
  );
};
