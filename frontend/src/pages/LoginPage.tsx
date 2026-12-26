import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Building2, Sparkles } from "lucide-react";
import { fetchDemoAccounts, type DemoAccountInfo, type DemoAccountsResponse } from "../api/demo";
import { AuthShell } from "../components/AuthShell";
import { Button } from "../components/ui";
import { useAuth } from "../context/AuthContext";

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [demoLoadingKey, setDemoLoadingKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [demoInfo, setDemoInfo] = useState<DemoAccountsResponse | null>(null);

  useEffect(() => {
    fetchDemoAccounts()
      .then((res) => {
        if (res.enabled) setDemoInfo(res);
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login({ email, password });
      navigate(from, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoLogin = async (acct: DemoAccountInfo) => {
    if (!demoInfo?.demo_password) return;
    setError(null);
    setDemoLoadingKey(acct.key);
    try {
      await login({ email: acct.email, password: demoInfo.demo_password });
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : `Demo sign-in failed for ${acct.role_label}.`);
    } finally {
      setDemoLoadingKey(null);
    }
  };

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Sign in with your enterprise credentials or explore the Nexora demo company."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div role="alert" className="eip-alert-error text-xs">
            {error}
          </div>
        )}

        <div>
          <label htmlFor="email" className="mb-1.5 block text-xs font-medium text-ink-secondary">
            Work email
          </label>
          <input
            id="email"
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@company.com"
            className="eip-input"
          />
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <label htmlFor="password" className="block text-xs font-medium text-ink-secondary">
              Password
            </label>
            <Link
              to="/forgot-password"
              className="text-xs font-medium text-violet-400 transition hover:text-violet-300"
            >
              Forgot password?
            </Link>
          </div>
          <input
            id="password"
            type="password"
            required
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="eip-input"
          />
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          loading={submitting}
          className="mt-2 w-full"
        >
          {submitting ? "Signing in…" : "Sign in"}
        </Button>

        <p className="pt-1 text-center text-xs text-ink-muted">
          Setting up a new organization?{" "}
          <Link
            to="/register"
            className="font-medium text-violet-400 transition hover:text-violet-300"
          >
            Create workspace
          </Link>
        </p>
      </form>

      {demoInfo?.enabled && demoInfo.accounts.length > 0 && (
        <div className="mt-6 border-t border-line pt-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <div className="flex h-6 w-6 items-center justify-center rounded-md bg-violet-500/15 text-violet-300">
                <Building2 className="h-3.5 w-3.5" />
              </div>
              <div>
                <p className="text-xs font-semibold text-ink-primary">
                  Demo Company — Nexora Technologies
                </p>
                <p className="text-[10.5px] text-ink-muted">
                  Hyderabad • 50 employees • 19 docs
                </p>
              </div>
            </div>
            <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-amber-300">
              DEMO DATA
            </span>
          </div>

          <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {demoInfo.accounts.map((acct) => (
              <button
                key={acct.key}
                type="button"
                disabled={Boolean(demoLoadingKey)}
                onClick={() => void handleDemoLogin(acct)}
                className="group flex items-center justify-between gap-2 rounded-lg border border-line bg-surface-secondary/80 px-2.5 py-2 text-left transition hover:border-violet-500/40 hover:bg-violet-500/10 disabled:opacity-50"
              >
                <div className="min-w-0">
                  <p className="truncate text-[11.5px] font-medium text-ink-primary">
                    {acct.role_label}
                  </p>
                  <p className="truncate text-[10px] text-ink-muted">
                    {acct.full_name.replace(" (Admin)", "")} • {acct.department}
                  </p>
                </div>
                <Sparkles
                  className={`h-3 w-3 shrink-0 text-violet-400 transition ${
                    demoLoadingKey === acct.key ? "animate-spin" : "opacity-60 group-hover:opacity-100"
                  }`}
                />
              </button>
            ))}
          </div>
          <p className="mt-2.5 text-[10.5px] leading-relaxed text-ink-muted">
            Fictional demo organization. Click any role to sign in using real Argon2id + JWT
            authentication with backend-enforced RBAC.
          </p>
        </div>
      )}
    </AuthShell>
  );
};
