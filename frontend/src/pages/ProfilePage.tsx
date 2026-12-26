import React, { useState } from "react";
import { LogOut, ShieldCheck } from "lucide-react";
import { updateCurrentUser } from "../api/auth";
import { Button, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export const ProfilePage: React.FC = () => {
  const { user, refreshProfile, logout } = useAuth();
  const { notify } = useToast();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  if (!user) return null;

  const handleSaveName = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      await updateCurrentUser({ full_name: fullName });
      await refreshProfile();
      setMessage("Profile updated successfully.");
      notify({ title: "Profile updated", variant: "success" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      await updateCurrentUser({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setMessage("Password updated. Other active sessions have been revoked.");
      notify({ title: "Password updated", description: "Other sessions revoked.", variant: "success" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to change password.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Account • Identity & Security"
        title="User Profile"
        description="Manage your account identity, password credentials, active sessions, and server-enforced RBAC permissions."
        actions={
          <Button
            variant="danger"
            onClick={() => void logout(true)}
            icon={<LogOut className="h-3.5 w-3.5" />}
          >
            Sign out all devices
          </Button>
        }
      />

      {error && <div className="eip-alert-error">{error}</div>}
      {message && <div className="eip-alert-success">{message}</div>}

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="eip-panel p-6">
          <h3 className="text-sm font-semibold text-ink-primary">Account Details</h3>
          <form onSubmit={handleSaveName} className="mt-5 space-y-4">
            <div>
              <label className="eip-label mb-1">Email</label>
              <p className="text-sm font-medium text-ink-primary">{user.email}</p>
            </div>
            <div>
              <label className="eip-label mb-1">Organization &amp; Role</label>
              <p className="text-sm text-ink-secondary">
                {user.organization.name} —{" "}
                <span className="font-medium text-violet-300">{user.role_label}</span>
              </p>
            </div>
            <div>
              <label htmlFor="profileName" className="eip-label mb-1.5">
                Full Name
              </label>
              <input
                id="profileName"
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="eip-input"
              />
            </div>
            <Button type="submit" variant="primary" loading={saving}>
              Save changes
            </Button>
          </form>
        </section>

        <section className="eip-panel p-6">
          <h3 className="text-sm font-semibold text-ink-primary">Change Password</h3>
          <form onSubmit={handleChangePassword} className="mt-5 space-y-4">
            <div>
              <label htmlFor="curPwd" className="eip-label mb-1.5">
                Current Password
              </label>
              <input
                id="curPwd"
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="eip-input"
              />
            </div>
            <div>
              <label htmlFor="newPwd" className="eip-label mb-1.5">
                New Password
              </label>
              <input
                id="newPwd"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="eip-input"
              />
            </div>
            <Button type="submit" variant="secondary" loading={saving}>
              Update password
            </Button>
          </form>
        </section>
      </div>

      <section className="eip-panel p-6">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-violet-400" />
          <h3 className="text-sm font-semibold text-ink-primary">Assigned RBAC Permissions</h3>
        </div>
        <p className="mt-1 text-xs text-ink-muted">
          Enforced server-side for every API request and retrieval query.
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          {user.permissions.map((perm) => (
            <span
              key={perm}
              className="rounded-lg border border-line bg-surface-secondary px-2.5 py-1 font-mono text-[11px] text-ink-secondary"
            >
              {perm}
            </span>
          ))}
        </div>
      </section>
    </div>
  );
};
