import { apiClient } from "./client";
import type {
  AuditLogPage,
  InvitationRecord,
  InvitationVerifyResponse,
  ManagedUser,
  OrganizationDetail,
  RoleName,
} from "../types/auth";

export async function listOrganizations(): Promise<OrganizationDetail[]> {
  const { data } = await apiClient.get<OrganizationDetail[]>("/organizations");
  return data;
}

export async function createOrganization(payload: {
  name: string;
  slug?: string;
  description?: string;
}): Promise<OrganizationDetail> {
  const { data } = await apiClient.post<OrganizationDetail>("/organizations", payload);
  return data;
}

export async function updateOrganization(
  orgId: string,
  payload: { name?: string; description?: string }
): Promise<OrganizationDetail> {
  const { data } = await apiClient.patch<OrganizationDetail>(`/organizations/${orgId}`, payload);
  return data;
}

export async function listOrgUsers(organizationId?: string): Promise<ManagedUser[]> {
  const { data } = await apiClient.get<ManagedUser[]>("/users", {
    params: organizationId ? { organization_id: organizationId } : undefined,
  });
  return data;
}

export async function updateOrgUser(
  userId: string,
  payload: { full_name?: string; is_active?: boolean }
): Promise<ManagedUser> {
  const { data } = await apiClient.patch<ManagedUser>(`/users/${userId}`, payload);
  return data;
}

export async function assignOrgUserRole(userId: string, role: RoleName): Promise<ManagedUser> {
  const { data } = await apiClient.patch<ManagedUser>(`/users/${userId}/role`, { role });
  return data;
}

export async function listInvitations(orgId: string): Promise<InvitationRecord[]> {
  const { data } = await apiClient.get<InvitationRecord[]>(`/organizations/${orgId}/invitations`);
  return data;
}

export async function createInvitation(
  orgId: string,
  payload: { email: string; role: RoleName }
): Promise<InvitationRecord> {
  const { data } = await apiClient.post<InvitationRecord>(
    `/organizations/${orgId}/invitations`,
    payload
  );
  return data;
}

export async function revokeInvitation(orgId: string, invitationId: string): Promise<void> {
  await apiClient.delete(`/organizations/${orgId}/invitations/${invitationId}`);
}

export async function verifyInvitation(token: string): Promise<InvitationVerifyResponse> {
  const { data } = await apiClient.get<InvitationVerifyResponse>(
    "/organizations/invitations/verify",
    { params: { token } }
  );
  return data;
}

export async function fetchAuditLogs(params?: {
  action?: string;
  outcome?: string;
  limit?: number;
  offset?: number;
  organization_id?: string;
}): Promise<AuditLogPage> {
  const { data } = await apiClient.get<AuditLogPage>("/audit-logs", { params });
  return data;
}
