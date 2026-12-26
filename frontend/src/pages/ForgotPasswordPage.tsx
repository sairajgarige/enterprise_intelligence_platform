import React, { useState } from "react";
import { Link } from "react-router-dom";
import { confirmPasswordResetApi, requestPasswordResetApi } from "../api/auth";
import { AuthShell } from "../components/AuthShell";
import { Button } from "../components/ui";

export const ForgotPasswordPage: React.FC = () => {
  const [step, setStep] = useState<"request" | "confirm" | "done">("request");
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await requestPasswordResetApi(email);
      setMessage(res.message);
      if (res.dev_reset_token) {
        setToken(res.dev_reset_token);
      }
      setStep("confirm");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await confirmPasswordResetApi(token, newPassword);
      setMessage(res.message);
      setStep("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Request a single-use reset token and configure a new secure password."
    >
      <div className="space-y-4">
        {error && (
          <div role="alert" className="eip-alert-error text-xs">
            {error}
          </div>
        )}
        {message && <div className="eip-alert-success text-xs">{message}</div>}

        {step === "request" && (
          <form onSubmit={handleRequest} className="space-y-4">
            <div>
              <label htmlFor="resetEmail" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                Work email
              </label>
              <input
                id="resetEmail"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@company.com"
                className="eip-input"
              />
            </div>
            <Button type="submit" variant="primary" size="lg" loading={submitting} className="w-full">
              {submitting ? "Submitting…" : "Send reset instructions"}
            </Button>
            <button
              type="button"
              onClick={() => setStep("confirm")}
              className="w-full text-center text-xs font-medium text-ink-muted transition hover:text-ink-primary"
            >
              Already have a reset token?
            </button>
          </form>
        )}

        {step === "confirm" && (
          <form onSubmit={handleConfirm} className="space-y-4">
            <div>
              <label htmlFor="resetToken" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                Reset token
              </label>
              <input
                id="resetToken"
                type="text"
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="eip-input font-mono text-xs"
              />
            </div>
            <div>
              <label htmlFor="newPassword" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                New password
              </label>
              <input
                id="newPassword"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="eip-input"
              />
            </div>
            <Button type="submit" variant="primary" size="lg" loading={submitting} className="w-full">
              {submitting ? "Updating password…" : "Reset password"}
            </Button>
          </form>
        )}

        <p className="pt-2 text-center text-xs text-ink-muted">
          <Link to="/login" className="font-medium text-violet-400 transition hover:text-violet-300">
            Back to sign in
          </Link>
        </p>
      </div>
    </AuthShell>
  );
};
