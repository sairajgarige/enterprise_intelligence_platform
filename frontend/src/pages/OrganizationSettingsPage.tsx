import React, { useCallback, useEffect, useState } from "react";
import { Building2 } from "lucide-react";
import {
  createOrganization,
  listOrganizations,
  updateOrganization,
} from "../api/organizations";
import { StatusBadge } from "../components/StatusBadge";
import { Button, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { OrganizationDetail } from "../types/auth";

export const OrganizationSettingsPage: React.FC = () => {
  const { user, hasPermission, refreshProfile } = useAuth();
  const { notify } = useToast();
  const canUpdate = hasPermission("org:update");
  const canCreate = hasPermission("org:create");

  const [orgs, setOrgs] = useState<OrganizationDetail[]>([]);
  const [selectedOrgId, setSelectedOrgId] = useState<string>("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [newOrgName, setNewOrgName] = useState("");
  const [newOrgSlug, setNewOrgSlug] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadOrgs = useCallback(async () => {
    try {
      const list = await listOrganizations();
      setOrgs(list);
      const target = list.find((o) => o.id === selectedOrgId) ?? list[0];
      if (target) {
        setSelectedOrgId(target.id);
        setName(target.name);
        setDescription(target.description ?? "");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load organizations.");
    }
  }, [selectedOrgId]);

  useEffect(() => {
    void loadOrgs();
  }, [loadOrgs]);

  const activeOrg = orgs.find((o) => o.id === selectedOrgId);

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeOrg) return;
    setError(null);
    setMessage(null);
    try {
      await updateOrganization(activeOrg.id, { name, description });
      await loadOrgs();
      if (activeOrg.id === user?.organization_id) {
        await refreshProfile();
      }
      setMessage("Organization profile updated.");
      notify({ title: "Organization updated", variant: "success" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update organization.");
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const created = await createOrganization({
        name: newOrgName,
        ...(newOrgSlug ? { slug: newOrgSlug } : {}),
      });
      setNewOrgName("");
      setNewOrgSlug("");
      setMessage(`Organization "${created.name}" created.`);
      notify({ title: "Organization created", description: created.name, variant: "success" });
      await loadOrgs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create organization.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Management • Tenant Profile"
        title="Organization Settings"
        description="Manage tenant identity and metadata with strict backend organization isolation."
      />

      {error && <div className="eip-alert-error">{error}</div>}
      {message && <div className="eip-alert-success">{message}</div>}

      {activeOrg && (
        <section className="eip-panel p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-5">
            <div className="flex items-center gap-3.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-500/25 bg-violet-500/10 text-violet-300">
                <Building2 className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-semibold text-ink-primary">{activeOrg.name}</h3>
                <p className="font-mono text-xs text-ink-muted">
                  slug: {activeOrg.slug} • {activeOrg.member_count} member(s)
                </p>
              </div>
            </div>
            <StatusBadge status={activeOrg.is_active ? "ready" : "down"} />
          </div>

          <form onSubmit={handleUpdate} className="mt-5 max-w-xl space-y-4">
            <div>
              <label htmlFor="orgNameInput" className="eip-label mb-1.5">
                Organization Name
              </label>
              <input
                id="orgNameInput"
                type="text"
                required
                disabled={!canUpdate}
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="eip-input"
              />
            </div>
            <div>
              <label htmlFor="orgDescInput" className="eip-label mb-1.5">
                Description
              </label>
              <textarea
                id="orgDescInput"
                rows={3}
                disabled={!canUpdate}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="eip-input"
              />
            </div>
            {canUpdate && (
              <Button type="submit" variant="primary">
                Save organization profile
              </Button>
            )}
          </form>
        </section>
      )}

      {canCreate && (
        <section className="eip-panel p-6">
          <h3 className="mb-4 text-sm font-semibold text-ink-primary">
            Create New Organization (Super Admin)
          </h3>
          <form onSubmit={handleCreate} className="flex flex-wrap items-end gap-3">
            <div className="min-w-[200px] flex-1">
              <label htmlFor="newOrgName" className="eip-label mb-1.5">
                Name
              </label>
              <input
                id="newOrgName"
                type="text"
                required
                value={newOrgName}
                onChange={(e) => setNewOrgName(e.target.value)}
                className="eip-input"
              />
            </div>
            <div className="w-52">
              <label htmlFor="newOrgSlug" className="eip-label mb-1.5">
                Slug (optional)
              </label>
              <input
                id="newOrgSlug"
                type="text"
                pattern="[a-z0-9-]+"
                value={newOrgSlug}
                onChange={(e) => setNewOrgSlug(e.target.value)}
                placeholder="new-tenant"
                className="eip-input font-mono text-xs"
              />
            </div>
            <Button type="submit" variant="secondary">
              Create org
            </Button>
          </form>
        </section>
      )}
    </div>
  );
};
