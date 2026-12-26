export type RoleName =
  | "super_admin"
  | "org_admin"
  | "business_manager"
  | "hr_manager"
  | "data_analyst"
  | "support_manager"
  | "it_ops_manager"
  | "employee";

export interface OrganizationSummary {
  id: string;
  name: string;
  slug: string;
  is_active: boolean;
}

export interface UserProfile {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: RoleName;
  role_label: string;
  is_active: boolean;
  is_verified: boolean;
  last_login_at: string | null;
  created_at: string;
  permissions: string[];
  organization: OrganizationSummary;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface OrganizationDetail {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  is_active: boolean;
  settings: Record<string, unknown>;
  member_count: number;
  created_at: string;
  updated_at: string;
}

export interface ManagedUser {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: RoleName;
  role_label: string;
  is_active: boolean;
  is_verified: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface InvitationRecord {
  id: string;
  organization_id: string;
  email: string;
  role: RoleName;
  role_label: string;
  status: "pending" | "accepted" | "revoked" | "expired";
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
  dev_invitation_token?: string | null;
}

export interface InvitationVerifyResponse {
  valid: boolean;
  organization_name: string;
  email: string;
  role: RoleName;
  role_label: string;
  expires_at: string;
}

export interface AuditLogItem {
  id: string;
  organization_id: string | null;
  actor_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  outcome: "success" | "failure" | "denied";
  ip_address: string | null;
  user_agent: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface AuditLogPage {
  items: AuditLogItem[];
  total: number;
  limit: number;
  offset: number;
}

export const ASSIGNABLE_ROLES: Array<{ value: RoleName; label: string }> = [
  { value: "org_admin", label: "Organization Administrator" },
  { value: "business_manager", label: "Business Manager" },
  { value: "hr_manager", label: "HR Manager" },
  { value: "data_analyst", label: "Data Analyst" },
  { value: "support_manager", label: "Customer Support Manager" },
  { value: "it_ops_manager", label: "IT Operations Manager" },
  { value: "employee", label: "Employee" },
];
