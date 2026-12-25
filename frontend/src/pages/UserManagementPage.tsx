import React, { useCallback, useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import {
  assignOrgUserRole,
  createInvitation,
  listInvitations,
  listOrgUsers,
  revokeInvitation,
  updateOrgUser,
} from "../api/organizations";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import {
  ASSIGNABLE_ROLES,
  type InvitationRecord,
  type ManagedUser,
  type RoleName,
} from "../types/auth";

export const UserManagementPage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const canInvite = hasPermission("users:invite");
  const canAssignRole = hasPermission("users:assign_role");
  const canUpdate = hasPermission("users:update");

  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [invitations, setInvitations] = useState<InvitationRecord[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<RoleName>("employee");
  const [createdInviteToken, setCreatedInviteToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!user) return;
    setError(null);
    try {
      const userList = await listOrgUsers();
      setUsers(userList);
      if (canInvite) {
        const invList = await listInvitations(user.organization_id);
        setInvitations(invList);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load user directory.");
    }
  }, [user, canInvite]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setError(null);
    setMessage(null);
    setCreatedInviteToken(null);
    try {
      const inv = await createInvitation(user.organization_id, {
        email: inviteEmail,
        role: inviteRole,
      });
      setInviteEmail("");
      setMessage(`Invitation created for ${inv.email} as ${inv.role_label}.`);
      if (inv.dev_invitation_token) {
        setCreatedInviteToken(inv.dev_invitation_token);
      }
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create invitation.");
    }
  };

  const handleRoleChange = async (userId: string, role: RoleName) => {
    setError(null);
    setMessage(null);
    try {
      await assignOrgUserRole(userId, role);
      setMessage("User role updated.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to assign role.");
    }
  };

  const handleToggleActive = async (target: ManagedUser) => {
    setError(null);
    setMessage(null);
    try {
      await updateOrgUser(target.id, { is_active: !target.is_active });
      setMessage(`${target.full_name} is now ${target.is_active ? "deactivated" : "active"}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update user status.");
    }
  };

  const handleRevokeInvite = async (invitationId: string) => {
    if (!user) return;
    setError(null);
    try {
      await revokeInvitation(user.organization_id, invitationId);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to revoke invitation.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          User &amp; Role Management
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Organization-scoped member directory for <strong>{user?.organization.name}</strong>.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {message}
          {createdInviteToken && (
            <div className="mt-2 font-mono text-xs text-emerald-900">
              Dev invite link: /register?invite={createdInviteToken}
            </div>
          )}
        </div>
      )}

      {canInvite && (
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <UserPlus className="h-4 w-4 text-indigo-600" />
            <h3 className="text-sm font-semibold text-slate-900">Invite Organization Member</h3>
          </div>
          <form onSubmit={handleInvite} className="mt-4 flex flex-wrap items-end gap-3">
            <div className="min-w-[220px] flex-1">
              <label htmlFor="inviteEmail" className="block text-xs font-medium text-slate-600">
                Email address
              </label>
              <input
                id="inviteEmail"
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="colleague@company.com"
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
            <div className="w-56">
              <label htmlFor="inviteRole" className="block text-xs font-medium text-slate-600">
                Assigned role
              </label>
              <select
                id="inviteRole"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as RoleName)}
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              >
                {ASSIGNABLE_ROLES.map((r) => (
                  <option key={r.value} value={r.value}>
                    {r.label}
                  </option>
                ))}
              </select>
            </div>
            <button
              type="submit"
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
            >
              Send invite
            </button>
          </form>
        </section>
      )}

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-100 px-6 py-4">
          <h3 className="text-sm font-semibold text-slate-900">Members ({users.length})</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-6 py-3">User</th>
                <th className="px-6 py-3">Role</th>
                <th className="px-6 py-3">Status</th>
                {canUpdate && <th className="px-6 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {users.map((member) => (
                <tr key={member.id}>
                  <td className="px-6 py-4">
                    <p className="font-medium text-slate-900">{member.full_name}</p>
                    <p className="text-xs text-slate-500">{member.email}</p>
                  </td>
                  <td className="px-6 py-4">
                    {canAssignRole && member.role !== "super_admin" ? (
                      <select
                        value={member.role}
                        onChange={(e) => void handleRoleChange(member.id, e.target.value as RoleName)}
                        className="rounded-md border border-slate-300 px-2.5 py-1 text-xs text-slate-800"
                      >
                        {ASSIGNABLE_ROLES.map((r) => (
                          <option key={r.value} value={r.value}>
                            {r.label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="text-xs font-medium text-slate-700">{member.role_label}</span>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    <StatusBadge status={member.is_active ? "ready" : "down"} />
                  </td>
                  {canUpdate && (
                    <td className="px-6 py-4 text-right">
                      {member.id !== user?.id && member.role !== "super_admin" && (
                        <button
                          type="button"
                          onClick={() => void handleToggleActive(member)}
                          className="text-xs font-medium text-indigo-600 hover:text-indigo-800"
                        >
                          {member.is_active ? "Deactivate" : "Reactivate"}
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {canInvite && invitations.length > 0 && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-6 py-4">
            <h3 className="text-sm font-semibold text-slate-900">
              Invitations ({invitations.length})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-6 py-3">Email</th>
                  <th className="px-6 py-3">Role</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {invitations.map((inv) => (
                  <tr key={inv.id}>
                    <td className="px-6 py-3 text-slate-800">{inv.email}</td>
                    <td className="px-6 py-3 text-xs text-slate-600">{inv.role_label}</td>
                    <td className="px-6 py-3">
                      <StatusBadge status={inv.status} />
                    </td>
                    <td className="px-6 py-3 text-right">
                      {inv.status === "pending" && (
                        <button
                          type="button"
                          onClick={() => void handleRevokeInvite(inv.id)}
                          className="text-xs font-medium text-rose-600 hover:text-rose-800"
                        >
                          Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
};
