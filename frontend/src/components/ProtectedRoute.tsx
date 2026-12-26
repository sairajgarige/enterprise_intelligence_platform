import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { ShieldBan } from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface ProtectedRouteProps {
  children: React.ReactNode;
  requiredPermission?: string;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  children,
  requiredPermission,
}) => {
  const { isAuthenticated, loading, hasPermission } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex h-full min-h-screen flex-col items-center justify-center gap-3 bg-surface-canvas">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-violet-500/20 border-t-violet-400" />
        <p className="text-xs font-medium tracking-wide text-ink-muted">
          Verifying workspace session…
        </p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (requiredPermission && !hasPermission(requiredPermission)) {
    return (
      <div className="mx-auto max-w-lg py-16">
        <div className="rounded-2xl border border-rose-500/25 bg-rose-500/[0.06] p-6 text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-rose-500/10 text-rose-300 ring-1 ring-inset ring-rose-500/20">
            <ShieldBan className="h-5 w-5" />
          </div>
          <h2 className="text-base font-semibold text-ink-primary">Access Restricted</h2>
          <p className="mt-1.5 text-sm text-ink-secondary">
            Your current role does not include the required permission (
            <code className="rounded bg-white/[0.06] px-1.5 py-0.5 font-mono text-xs text-rose-200">
              {requiredPermission}
            </code>
            ) to view this module.
          </p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};
