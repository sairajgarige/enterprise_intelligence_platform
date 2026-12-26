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
import { Button, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import {
  ASSIGNABLE_ROLES,
  type InvitationRecord,
  type ManagedUser,
  type RoleName,
} from "../types/auth";

export const UserManagementPage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const { notify } = useToast();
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
      notify({ title: "Invitation created", description: inv.email, variant: "success" });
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
      notify({ title: "Role updated", variant: "success" });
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
      <PageHeader
        eyebrow="Management • RBAC Administration"
        title="Administration"
        description={`Organization-scoped user directory and invitations for ${user?.organization.name ?? "your workspace"}.`}
      />

      {error && <div className="eip-alert-error">{error}</div>}
      {message && (
        <div className="eip-alert-success">
          {message}
          {createdInviteToken && (
            <div className="mt-2 rounded-lg bg-black/30 px-3 py-1.5 font-mono text-xs text-emerald-200">
              Dev invite link: /register?invite={createdInviteToken}
            </div>
          )}
        </div>
      )}

      {canInvite && (
        <section className="eip-panel p-6">
          <div className="mb-4 flex items-center gap-2">
            <UserPlus className="h-4 w-4 text-violet-400" />
            <h3 className="text-sm font-semibold text-ink-primary">Invite Organization Member</h3>
          </div>
          <form onSubmit={handleInvite} className="flex flex-wrap items-end gap-3">
            <div className="min-w-[220px] flex-1">
              <label htmlFor="inviteEmail" className="eip-label mb-1.5">
                Email Address
              </label>
              <input
                id="inviteEmail"
                type="email"
                required
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="colleague@company.com"
                className="eip-input"
              />
            </div>
            <div className="w-56">
              <label htmlFor="inviteRole" className="eip-label mb-1.5">
                Assigned Role
              </label>
              <select
                id="inviteRole"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as RoleName)}
                className="eip-select w-full"
              >
                {ASSIGNABLE_ROLES.map((r) => (
                  <option key={r.value} value={r.value}>
                    {r.label}
                  </option>
                ))}
              </select>
            </div>
            <Button type="submit" variant="primary" icon={<UserPlus className="h-3.5 w-3.5" />}>
              Send invite
            </Button>
          </form>
        </section>
      )}

      <section className="eip-panel overflow-hidden">
        <div className="border-b border-line px-5 py-3.5">
          <h3 className="text-sm font-semibold text-ink-primary">Members ({users.length})</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line-subtle text-sm">
            <thead className="eip-table-head">
              <tr>
                <th className="px-5 py-3">User</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Status</th>
                {canUpdate && <th className="px-5 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="eip-table-body">
              {users.map((member) => (
                <tr key={member.id} className="hover:bg-white/[0.02]">
                  <td className="px-5 py-3.5">
                    <p className="font-medium text-ink-primary">{member.full_name}</p>
                    <p className="text-xs text-ink-muted">{member.email}</p>
                  </td>
                  <td className="px-5 py-3.5">
                    {canAssignRole && member.role !== "super_admin" ? (
                      <select
                        value={member.role}
                        onChange={(e) => void handleRoleChange(member.id, e.target.value as RoleName)}
                        className="eip-select py-1 text-xs"
                      >
                        {ASSIGNABLE_ROLES.map((r) => (
                          <option key={r.value} value={r.value}>
                            {r.label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="text-xs font-medium text-ink-secondary">{member.role_label}</span>
                    )}
                  </td>
                  <td className="px-5 py-3.5">
                    <StatusBadge status={member.is_active ? "ready" : "down"} />
                  </td>
                  {canUpdate && (
                    <td className="px-5 py-3.5 text-right">
                      {member.id !== user?.id && member.role !== "super_admin" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => void handleToggleActive(member)}
                          className="text-violet-300"
                        >
                          {member.is_active ? "Deactivate" : "Reactivate"}
                        </Button>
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
        <section className="eip-panel overflow-hidden">
          <div className="border-b border-line px-5 py-3.5">
            <h3 className="text-sm font-semibold text-ink-primary">
              Invitations ({invitations.length})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line-subtle text-sm">
              <thead className="eip-table-head">
                <tr>
                  <th className="px-5 py-3">Email</th>
                  <th className="px-5 py-3">Role</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="eip-table-body">
                {invitations.map((inv) => (
                  <tr key={inv.id} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-3 text-ink-primary">{inv.email}</td>
                    <td className="px-5 py-3 text-xs text-ink-secondary">{inv.role_label}</td>
                    <td className="px-5 py-3">
                      <StatusBadge status={inv.status} />
                    </td>
                    <td className="px-5 py-3 text-right">
                      {inv.status === "pending" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-rose-300 hover:bg-rose-500/10"
                          onClick={() => void handleRevokeInvite(inv.id)}
                        >
                          Revoke
                        </Button>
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
