import { apiClient } from "./client";
import type {
  ConversationSummary,
  DocumentChunkItem,
  DocumentItem,
  MessageItem,
  RAGQueryResponse,
  RetrievalMode,
} from "../types/rag";

export async function listDocuments(): Promise<DocumentItem[]> {
  const { data } = await apiClient.get<DocumentItem[]>("/documents");
  return data;
}

export async function uploadDocument(params: {
  file: File;
  title?: string;
  allowedRoles?: string[];
  chunkSize?: number;
  chunkOverlap?: number;
}): Promise<DocumentItem> {
  const form = new FormData();
  form.append("file", params.file);
  if (params.title) form.append("title", params.title);
  if (params.allowedRoles && params.allowedRoles.length > 0) {
    form.append("allowed_roles", JSON.stringify(params.allowedRoles));
  }
  if (params.chunkSize) form.append("chunk_size", String(params.chunkSize));
  if (params.chunkOverlap !== undefined) {
    form.append("chunk_overlap", String(params.chunkOverlap));
  }

  const { data } = await apiClient.post<DocumentItem>("/documents/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 60000,
  });
  return data;
}

export async function getDocumentChunks(documentId: string): Promise<DocumentChunkItem[]> {
  const { data } = await apiClient.get<DocumentChunkItem[]>(`/documents/${documentId}/chunks`);
  return data;
}

export async function deleteDocument(documentId: string): Promise<void> {
  await apiClient.delete(`/documents/${documentId}`);
}

export async function queryKnowledgeAssistant(payload: {
  question: string;
  conversation_id?: string | null;
  mode: RetrievalMode;
  top_k?: number;
  use_reranker: boolean;
}): Promise<RAGQueryResponse> {
  const { data } = await apiClient.post<RAGQueryResponse>("/rag/query", payload, {
    timeout: 90000,
  });
  return data;
}

export async function listConversations(): Promise<ConversationSummary[]> {
  const { data } = await apiClient.get<ConversationSummary[]>("/rag/conversations");
  return data;
}

export async function listConversationMessages(conversationId: string): Promise<MessageItem[]> {
  const { data } = await apiClient.get<MessageItem[]>(
    `/rag/conversations/${conversationId}/messages`
  );
  return data;
}

export async function deleteConversation(conversationId: string): Promise<void> {
  await apiClient.delete(`/rag/conversations/${conversationId}`);
}
