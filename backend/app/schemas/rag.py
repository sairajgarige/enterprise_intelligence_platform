"""Pydantic schemas for document ingestion, RAG chat, citations, and evaluation."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    """Document metadata and ingestion status returned by management endpoints."""

    id: uuid.UUID
    organization_id: uuid.UUID
    uploaded_by_id: uuid.UUID | None = None
    title: str
    filename: str
    mime_type: str
    size_bytes: int
    checksum_sha256: str
    status: str
    chunk_count: int
    allowed_roles: list[str]
    error_message: str | None = None
    processed_at: datetime | None = None
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class DocumentChunkResponse(BaseModel):
    """Chunk inspection payload for debugging and audit transparency."""

    id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    content: str
    char_count: int
    token_count: int
    embedding_model: str | None = None
    has_embedding: bool
    allowed_roles: list[str]
    metadata_json: dict[str, Any]


class CitationResponse(BaseModel):
    """Verifiable citation mapped to a real retrieved document chunk."""

    source_index: int
    document_id: str
    chunk_id: str
    document_title: str
    filename: str
    chunk_index: int
    page: int | None = None
    sheet: str | None = None
    excerpt: str
    semantic_score: float
    bm25_score: float
    hybrid_score: float
    rerank_score: float | None = None
    score: float
    referenced_in_answer: bool


class RAGSearchRequest(BaseModel):
    """Direct hybrid retrieval query payload."""

    query: str = Field(min_length=2, max_length=2000)
    mode: Literal["semantic", "bm25", "hybrid"] = "hybrid"
    top_k: int = Field(default=5, ge=1, le=20)
    use_reranker: bool = True


class RAGSearchResultItem(BaseModel):
    """Single ranked chunk from `/api/v1/rag/search`."""

    chunk_id: str
    document_id: str
    document_title: str
    filename: str
    chunk_index: int
    content: str
    semantic_score: float
    bm25_score: float
    hybrid_score: float
    rerank_score: float | None = None
    final_score: float
    metadata: dict[str, Any]


class RAGSearchResponse(BaseModel):
    """Retrieval-only inspection output."""

    query: str
    mode: str
    reranked: bool
    latency_ms: float
    total_candidates: int
    results: list[RAGSearchResultItem]


class RAGQueryRequest(BaseModel):
    """Ask a grounded question against authorized organization documents."""

    question: str = Field(min_length=2, max_length=2000)
    conversation_id: uuid.UUID | None = None
    mode: Literal["semantic", "bm25", "hybrid"] = "hybrid"
    top_k: int = Field(default=5, ge=1, le=12)
    use_reranker: bool = True


class RAGQueryResponse(BaseModel):
    """Grounded assistant answer with verifiable citations and retrieval diagnostics."""

    conversation_id: uuid.UUID
    message_id: uuid.UUID
    question: str
    answer: str
    citations: list[CitationResponse]
    uncertain: bool
    retrieval_mode: str
    reranked: bool
    retrieved_count: int
    model_name: str
    provider: str
    latency_ms: float
    security_flags: list[str] = Field(default_factory=list)


class ConversationSummaryResponse(BaseModel):
    """Conversation thread listing item."""

    id: uuid.UUID
    title: str
    status: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class MessageItemResponse(BaseModel):
    """Persisted conversation message with grounded citations."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    citations: list[dict[str, Any]]
    token_count: int | None = None
    latency_ms: int | None = None
    model_name: str | None = None
    metadata_json: dict[str, Any]
    created_at: datetime


class RAGEvalRequest(BaseModel):
    """Trigger RAG evaluation against the documented benchmark dataset."""

    k: int = Field(default=3, ge=1, le=10)
    mode: Literal["semantic", "bm25", "hybrid"] = "hybrid"
    use_reranker: bool = True


class RAGEvalCaseResponse(BaseModel):
    question: str
    relevant_doc_ids: list[str]
    retrieved_doc_ids: list[str]
    recall_at_k: float
    precision_at_k: float
    mrr: float
    answer_relevance: float
    faithfulness: float
    citation_correctness: float
    latency_ms: float


class RAGEvalReportResponse(BaseModel):
    dataset_name: str
    dataset_license: str
    k: int
    mode: str
    reranked: bool
    total_cases: int
    avg_recall_at_k: float
    avg_precision_at_k: float
    avg_mrr: float
    avg_answer_relevance: float
    avg_faithfulness: float
    avg_citation_correctness: float
    avg_latency_ms: float
    cases: list[RAGEvalCaseResponse]
