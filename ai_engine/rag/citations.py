"""Grounded citation serialization and hallucinated-reference protection."""

from __future__ import annotations

import re
from typing import Any

from ai_engine.rag.retriever import RetrievedChunk

_CITATION_INDEX_RE = re.compile(r"\[Source\s+(\d+)\]", re.IGNORECASE)


def extract_valid_citation_indices(answer: str, max_index: int) -> list[int]:
    """Return sorted unique `[Source N]` indices referenced in `answer` that truly exist."""
    indices: set[int] = set()
    for match in _CITATION_INDEX_RE.finditer(answer):
        idx = int(match.group(1))
        if 1 <= idx <= max_index:
            indices.add(idx)
    return sorted(indices)


def strip_invalid_citations(answer: str, max_index: int) -> tuple[str, int]:
    """Remove fabricated `[Source N]` references pointing outside retrieved sources."""
    removed = 0

    def _replace(match: re.Match[str]) -> str:
        nonlocal removed
        idx = int(match.group(1))
        if 1 <= idx <= max_index:
            return match.group(0)
        removed += 1
        return ""

    cleaned = _CITATION_INDEX_RE.sub(_replace, answer)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned, removed


def build_citations(
    chunks: list[RetrievedChunk],
    answer: str,
    *,
    include_all_retrieved: bool = True,
) -> list[dict[str, Any]]:
    """Build verifiable citation objects mapped strictly to real retrieved chunks."""
    if not chunks:
        return []

    referenced = set(extract_valid_citation_indices(answer, len(chunks)))
    citations: list[dict[str, Any]] = []

    for idx, chunk in enumerate(chunks, start=1):
        if not include_all_retrieved and idx not in referenced:
            continue
        excerpt = chunk.content[:320].strip()
        if len(chunk.content) > 320:
            excerpt += "…"
        citations.append(
            {
                "source_index": idx,
                "document_id": chunk.document_id,
                "chunk_id": chunk.chunk_id,
                "document_title": chunk.document_title,
                "filename": chunk.filename,
                "chunk_index": chunk.chunk_index,
                "page": chunk.metadata.get("page"),
                "sheet": chunk.metadata.get("sheet"),
                "excerpt": excerpt,
                "semantic_score": chunk.semantic_score,
                "bm25_score": chunk.bm25_score,
                "hybrid_score": chunk.hybrid_score,
                "rerank_score": chunk.rerank_score,
                "score": chunk.final_score,
                "referenced_in_answer": idx in referenced,
            }
        )

    return citations
