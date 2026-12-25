import { apiClient } from "./client";
import type {
  CustomerAnalytics,
  CustomerTicketItem,
  NLPCatalogResponse,
} from "../types/nlp";

export async function analyzeTicketApi(payload: {
  subject: string;
  body: string;
  channel: string;
  ticket_type: string;
  persist: boolean;
  use_llm_summary: boolean;
}): Promise<CustomerTicketItem> {
  const { data } = await apiClient.post<CustomerTicketItem>("/nlp/tickets/analyze", payload, {
    timeout: 60000,
  });
  return data;
}

export async function listTicketsApi(filters?: {
  sentiment?: string;
  category?: string;
  priority?: string;
}): Promise<CustomerTicketItem[]> {
  const { data } = await apiClient.get<CustomerTicketItem[]>("/nlp/tickets", {
    params: filters,
  });
  return data;
}

export async function confirmTicketPriorityApi(
  ticketId: string,
  confirmedPriority: "low" | "medium" | "high"
): Promise<CustomerTicketItem> {
  const { data } = await apiClient.patch<CustomerTicketItem>(
    `/nlp/tickets/${ticketId}/confirm-priority`,
    { confirmed_priority: confirmedPriority }
  );
  return data;
}

export async function fetchCustomerAnalytics(): Promise<CustomerAnalytics> {
  const { data } = await apiClient.get<CustomerAnalytics>("/nlp/analytics");
  return data;
}

export async function fetchNLPCatalog(): Promise<NLPCatalogResponse> {
  const { data } = await apiClient.get<NLPCatalogResponse>("/nlp/models");
  return data;
}
