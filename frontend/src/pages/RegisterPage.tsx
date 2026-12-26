import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { verifyInvitation } from "../api/organizations";
import { AuthShell } from "../components/AuthShell";
import { Button } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import type { InvitationVerifyResponse } from "../types/auth";

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const inviteToken = searchParams.get("invite") ?? "";

  const [inviteInfo, setInviteInfo] = useState<InvitationVerifyResponse | null>(null);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!inviteToken) return;
    verifyInvitation(inviteToken)
      .then((info) => {
        setInviteInfo(info);
        setEmail(info.email);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Invalid invitation link.");
      });
  }, [inviteToken]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({
        email,
        full_name: fullName,
        password,
        ...(inviteToken
          ? { invitation_token: inviteToken }
          : { organization_name: organizationName }),
      });
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      title={inviteInfo ? `Join ${inviteInfo.organization_name}` : "Create your workspace"}
      subtitle={
        inviteInfo
          ? `Invited as ${inviteInfo.role_label}. Complete your profile below.`
          : "Register a new organization and become its Organization Administrator."
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div role="alert" className="eip-alert-error text-xs">
            {error}
          </div>
        )}

        {inviteInfo && (
          <div className="rounded-xl border border-violet-500/25 bg-violet-500/10 px-3.5 py-2.5 text-xs text-violet-200">
            Joining <strong>{inviteInfo.organization_name}</strong> as{" "}
            <strong>{inviteInfo.role_label}</strong>.
          </div>
        )}

        <div>
          <label htmlFor="fullName" className="mb-1.5 block text-xs font-medium text-ink-secondary">
            Full name
          </label>
          <input
            id="fullName"
            type="text"
            required
            minLength={2}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Alex Rivera"
            className="eip-input"
          />
        </div>

        <div>
          <label htmlFor="email" className="mb-1.5 block text-xs font-medium text-ink-secondary">
            Work email
          </label>
          <input
            id="email"
            type="email"
            required
            disabled={Boolean(inviteInfo)}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@company.com"
            className="eip-input"
          />
        </div>

        {!inviteToken && (
          <div>
            <label htmlFor="orgName" className="mb-1.5 block text-xs font-medium text-ink-secondary">
              Organization name
            </label>
            <input
              id="orgName"
              type="text"
              required
              minLength={2}
              value={organizationName}
              onChange={(e) => setOrganizationName(e.target.value)}
              placeholder="Acme Intelligence Corp"
              className="eip-input"
            />
          </div>
        )}

        <div>
          <label htmlFor="password" className="mb-1.5 block text-xs font-medium text-ink-secondary">
            Password
          </label>
          <input
            id="password"
            type="password"
            required
            minLength={8}
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="eip-input"
          />
          <p className="mt-1.5 text-[11px] text-ink-muted">
            Minimum 8 characters with uppercase, lowercase, digit, and special character.
          </p>
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          loading={submitting}
          className="w-full"
        >
          {submitting
            ? "Creating workspace…"
            : inviteToken
            ? "Accept invitation"
            : "Create workspace"}
        </Button>

        <p className="pt-2 text-center text-xs text-ink-muted">
          Already have an account?{" "}
          <Link
            to="/login"
            className="font-medium text-violet-400 transition hover:text-violet-300"
          >
            Sign in
          </Link>
        </p>
      </form>
    </AuthShell>
  );
};
