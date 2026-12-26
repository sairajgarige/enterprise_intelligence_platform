import { apiClient } from "./client";

export interface DemoAccountInfo {
  key: string;
  full_name: string;
  email: string;
  role: string;
  role_label: string;
  department: string;
  focus: string;
}

export interface DemoAccountsResponse {
  enabled: boolean;
  demo_label?: string;
  disclaimer?: string;
  organization: {
    name: string;
    slug: string;
    industry?: string;
    location?: string;
    employee_count?: number;
    departments?: string[];
  } | null;
  demo_password?: string;
  accounts: DemoAccountInfo[];
}

export interface DemoAuthorizedDoc {
  id: string;
  title: string;
  filename: string;
  department: string;
  status: string;
  chunk_count: number;
}

export interface DemoOverviewResponse {
  is_demo: boolean;
  demo_label: string;
  organization: {
    name: string;
    slug: string;
    industry: string;
    location: string;
    employee_count: number;
    departments: string[];
    description: string;
  };
  role: string;
  authorized_document_count: number;
  total_org_document_count: number | null;
  authorized_documents: DemoAuthorizedDoc[];
  hr: {
    total_employees: number;
    avg_attendance_pct: number;
    avg_performance_score: number;
    departments: Array<{
      department: string;
      headcount: number;
      avg_attendance_pct: number;
      avg_performance_score: number;
    }>;
    employees: Array<{
      employee_id: string;
      full_name: string;
      department: string;
      title: string;
      joining_date: string;
      attendance_pct: number;
      performance_score: number;
      annual_salary_inr: number;
    }>;
  } | null;
  sales: {
    total_revenue_inr: number;
    total_units_sold: number;
    transaction_count: number;
    top_product: string;
    top_product_revenue_inr: number;
    monthly_trends: Array<{ month: string; revenue_inr: number }>;
    by_product: Array<{ product: string; revenue_inr: number }>;
    by_region: Array<{ region: string; revenue_inr: number }>;
  } | null;
  finance: {
    total_allocated_inr: number;
    total_actual_inr: number;
    departments: Array<{
      department: string;
      allocated_budget_inr: number;
      actual_spend_inr: number;
      variance_inr: number;
      utilization_pct: number;
    }>;
  } | null;
  support: {
    total_tickets: number;
    high_priority_count: number;
    avg_resolution_hours: number;
    sentiment_distribution: Array<{ name: string; value: number }>;
    category_distribution: Array<{ name: string; value: number }>;
    priority_distribution: Array<{ name: string; value: number }>;
  } | null;
  it_ops: {
    server_count: number;
    open_anomaly_count: number;
    total_errors: number;
    servers: Array<{
      server_id: string;
      role: string;
      avg_cpu_pct: number;
      peak_cpu_pct: number;
      avg_memory_pct: number;
      avg_response_ms: number;
      total_errors: number;
      spike_count: number;
    }>;
    open_alerts: Array<{
      id: string;
      metric_name: string;
      observed_value: number;
      expected_baseline: number;
      anomaly_score: number;
      severity: string;
      timestamp: string;
    }>;
    incidents: Array<{
      incident_id: string;
      date: string;
      server_id: string;
      severity: string;
      duration_min: number;
      root_cause: string;
      resolution: string;
      status: string;
    }>;
  } | null;
}

export async function fetchDemoAccounts(): Promise<DemoAccountsResponse> {
  const { data } = await apiClient.get<DemoAccountsResponse>("/demo/accounts");
  return data;
}

export async function fetchDemoOverview(): Promise<DemoOverviewResponse> {
  const { data } = await apiClient.get<DemoOverviewResponse>("/demo/overview");
  return data;
}
