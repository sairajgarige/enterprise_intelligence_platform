export interface DocumentItem {
  id: string;
  organization_id: string;
  uploaded_by_id: string | null;
  title: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  checksum_sha256: string;
  status: "uploaded" | "processing" | "indexed" | "failed";
  chunk_count: number;
  allowed_roles: string[];
  error_message: string | null;
  processed_at: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface DocumentChunkItem {
  id: string;
  document_id: string;
  chunk_index: number;
  content: string;
  char_count: number;
  token_count: number;
  embedding_model: string | null;
  has_embedding: boolean;
  allowed_roles: string[];
  metadata_json: Record<string, unknown>;
}

export interface CitationItem {
  source_index: number;
  document_id: string;
  chunk_id: string;
  document_title: string;
  filename: string;
  chunk_index: number;
  page: number | null;
  sheet: string | null;
  excerpt: string;
  semantic_score: number;
  bm25_score: number;
  hybrid_score: number;
  rerank_score: number | null;
  score: number;
  referenced_in_answer: boolean;
}

export type RetrievalMode = "semantic" | "bm25" | "hybrid";

export interface RAGQueryResponse {
  conversation_id: string;
  message_id: string;
  question: string;
  answer: string;
  citations: CitationItem[];
  uncertain: boolean;
  retrieval_mode: RetrievalMode;
  reranked: boolean;
  retrieved_count: number;
  model_name: string;
  provider: string;
  latency_ms: number;
  security_flags: string[];
}

export interface ConversationSummary {
  id: string;
  title: string;
  status: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface MessageItem {
  id: string;
  conversation_id: string;
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  citations: CitationItem[];
  token_count: number | null;
  latency_ms: number | null;
  model_name: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
}
