import React, { useCallback, useEffect, useState } from "react";
import { Building2 } from "lucide-react";
import {
  createOrganization,
  listOrganizations,
  updateOrganization,
} from "../api/organizations";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import type { OrganizationDetail } from "../types/auth";

export const OrganizationSettingsPage: React.FC = () => {
  const { user, hasPermission, refreshProfile } = useAuth();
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
      await loadOrgs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create organization.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          Organization Settings
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Manage tenant profile details with strict backend organization isolation.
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
        </div>
      )}

      {activeOrg && (
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                <Building2 className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-base font-semibold text-slate-900">{activeOrg.name}</h3>
                <p className="font-mono text-xs text-slate-500">
                  slug: {activeOrg.slug} • {activeOrg.member_count} member(s)
                </p>
              </div>
            </div>
            <StatusBadge status={activeOrg.is_active ? "ready" : "down"} />
          </div>

          <form onSubmit={handleUpdate} className="mt-5 max-w-xl space-y-4">
            <div>
              <label htmlFor="orgNameInput" className="block text-sm font-medium text-slate-700">
                Organization name
              </label>
              <input
                id="orgNameInput"
                type="text"
                required
                disabled={!canUpdate}
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1.5 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
            <div>
              <label htmlFor="orgDescInput" className="block text-sm font-medium text-slate-700">
                Description
              </label>
              <textarea
                id="orgDescInput"
                rows={3}
                disabled={!canUpdate}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="mt-1.5 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-100 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
            {canUpdate && (
              <button
                type="submit"
                className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
              >
                Save organization profile
              </button>
            )}
          </form>
        </section>
      )}

      {canCreate && (
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Create New Organization (Super Admin)
          </h3>
          <form onSubmit={handleCreate} className="mt-4 flex flex-wrap items-end gap-3">
            <div className="min-w-[200px] flex-1">
              <label htmlFor="newOrgName" className="block text-xs font-medium text-slate-600">
                Name
              </label>
              <input
                id="newOrgName"
                type="text"
                required
                value={newOrgName}
                onChange={(e) => setNewOrgName(e.target.value)}
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div className="w-52">
              <label htmlFor="newOrgSlug" className="block text-xs font-medium text-slate-600">
                Slug (optional)
              </label>
              <input
                id="newOrgSlug"
                type="text"
                pattern="[a-z0-9-]+"
                value={newOrgSlug}
                onChange={(e) => setNewOrgSlug(e.target.value)}
                placeholder="new-tenant"
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs"
              />
            </div>
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
            >
              Create org
            </button>
          </form>
        </section>
      )}
    </div>
  );
};
