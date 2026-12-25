"""Hybrid retrieval (semantic + BM25 + RRF) with optional Cross-Encoder reranking."""

from __future__ import annotations

import logging
import re
import threading
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Literal

import numpy as np
from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize_for_bm25(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer suitable for BM25 lexical scoring."""
    return _TOKEN_RE.findall(text.lower())


@dataclass
class ChunkCandidate:
    """Pre-authorized chunk record passed into the retrieval/ranking pipeline."""

    chunk_id: str
    document_id: str
    document_title: str
    filename: str
    chunk_index: int
    content: str
    embedding: list[float] | None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RetrievedChunk:
    """Ranked chunk returned by semantic, BM25, or hybrid+reranked retrieval."""

    chunk_id: str
    document_id: str
    document_title: str
    filename: str
    chunk_index: int
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    semantic_score: float = 0.0
    bm25_score: float = 0.0
    hybrid_score: float = 0.0
    rerank_score: float | None = None
    final_score: float = 0.0


class CrossEncoderReranker:
    """Lazy-loaded Sentence Transformers CrossEncoder reranker."""

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-TinyBERT-L-2-v2",
        *,
        local_files_only: bool = False,
    ) -> None:
        self._model_name = model_name
        self._local_files_only = local_files_only
        self._model: Any = None
        self._lock = threading.Lock()

    def _load(self) -> Any:
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            from sentence_transformers import CrossEncoder

            logger.info("Loading CrossEncoder reranker '%s'", self._model_name)
            try:
                self._model = CrossEncoder(self._model_name, local_files_only=True)
            except Exception:
                if self._local_files_only:
                    raise
                self._model = CrossEncoder(self._model_name, local_files_only=False)
            return self._model

    def rerank(self, query: str, chunks: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
        """Score `(query, chunk.content)` pairs with the cross-encoder and return top K."""
        if not chunks:
            return []
        model = self._load()
        pairs = [(query, chunk.content) for chunk in chunks]
        raw_scores = model.predict(pairs, show_progress_bar=False)
        for chunk, raw in zip(chunks, raw_scores):
            score = float(raw)
            chunk.rerank_score = round(score, 4)
            # Sigmoid mapping keeps final score interpretable in [0, 1] while preserving order.
            sigmoid = float(1.0 / (1.0 + np.exp(-np.clip(score, -15.0, 15.0))))
            chunk.final_score = round(sigmoid, 4)
        ranked = sorted(chunks, key=lambda c: c.rerank_score or 0.0, reverse=True)
        return ranked[:top_k]


@lru_cache(maxsize=2)
def get_cross_encoder_reranker(
    model_name: str = "cross-encoder/ms-marco-TinyBERT-L-2-v2",
    local_files_only: bool = False,
) -> CrossEncoderReranker:
    """Return cached singleton CrossEncoderReranker."""
    return CrossEncoderReranker(model_name=model_name, local_files_only=local_files_only)


def retrieve_and_rank(
    *,
    query: str,
    query_embedding: list[float],
    candidates: list[ChunkCandidate],
    mode: Literal["semantic", "bm25", "hybrid"] = "hybrid",
    top_k: int = 5,
    candidate_k: int = 15,
    semantic_weight: float = 0.6,
    rrf_k: int = 60,
    reranker: CrossEncoderReranker | None = None,
) -> list[RetrievedChunk]:
    """Rank pre-authorized chunks via semantic, BM25, or hybrid RRF fusion + reranking."""
    if not candidates:
        return []

    n = len(candidates)
    semantic_scores = _compute_cosine_scores(query_embedding, candidates)
    bm25_scores = _compute_bm25_scores(query, candidates)

    semantic_order = np.argsort(-semantic_scores)
    bm25_order = np.argsort(-bm25_scores)

    semantic_ranks = {int(idx): rank + 1 for rank, idx in enumerate(semantic_order)}
    bm25_ranks = {int(idx): rank + 1 for rank, idx in enumerate(bm25_order)}

    # Normalize BM25 scores to [0, 1] for blended score visibility.
    bm25_max = float(np.max(bm25_scores)) if n > 0 else 0.0
    bm25_norm = bm25_scores / bm25_max if bm25_max > 0 else np.zeros(n, dtype=np.float32)

    results: list[RetrievedChunk] = []
    for i, cand in enumerate(candidates):
        sem = float(semantic_scores[i])
        bm_raw = float(bm25_scores[i])
        bm_n = float(bm25_norm[i])

        if mode == "semantic":
            hybrid = sem
        elif mode == "bm25":
            hybrid = bm_n
        else:
            rrf = (semantic_weight / (rrf_k + semantic_ranks[i])) + (
                (1.0 - semantic_weight) / (rrf_k + bm25_ranks[i])
            )
            blended = (semantic_weight * max(0.0, sem)) + ((1.0 - semantic_weight) * bm_n)
            # Combine normalized RRF with weighted blend to reward both consensus and score strength.
            hybrid = 0.5 * blended + 0.5 * (rrf * (rrf_k + 1))

        results.append(
            RetrievedChunk(
                chunk_id=cand.chunk_id,
                document_id=cand.document_id,
                document_title=cand.document_title,
                filename=cand.filename,
                chunk_index=cand.chunk_index,
                content=cand.content,
                metadata=cand.metadata,
                semantic_score=round(sem, 4),
                bm25_score=round(bm_raw, 4),
                hybrid_score=round(float(hybrid), 4),
                final_score=round(float(hybrid), 4),
            )
        )

    if mode == "semantic":
        results.sort(key=lambda c: c.semantic_score, reverse=True)
    elif mode == "bm25":
        results.sort(key=lambda c: c.bm25_score, reverse=True)
    else:
        results.sort(key=lambda c: c.hybrid_score, reverse=True)

    pool = results[: max(top_k, candidate_k)]
    if reranker is not None and mode in ("hybrid", "semantic"):
        try:
            return reranker.rerank(query, pool, top_k=top_k)
        except Exception as exc:
            logger.warning("Cross-encoder reranking failed; falling back to first-stage ranking: %s", exc)
            return pool[:top_k]

    return pool[:top_k]


def _compute_cosine_scores(query_embedding: list[float], candidates: list[ChunkCandidate]) -> np.ndarray:
    """Vectorized cosine similarity over candidate embeddings."""
    scores = np.zeros(len(candidates), dtype=np.float32)
    q = np.asarray(query_embedding, dtype=np.float32)
    q_norm = np.linalg.norm(q)
    if q_norm == 0.0:
        return scores
    q = q / q_norm

    valid_indices: list[int] = []
    valid_vecs: list[list[float]] = []
    for idx, cand in enumerate(candidates):
        if cand.embedding and len(cand.embedding) == len(query_embedding):
            valid_indices.append(idx)
            valid_vecs.append(cand.embedding)

    if not valid_indices:
        return scores

    matrix = np.asarray(valid_vecs, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    sims = (matrix / norms) @ q
    for pos, orig_idx in enumerate(valid_indices):
        scores[orig_idx] = float(sims[pos])
    return scores


def _compute_bm25_scores(query: str, candidates: list[ChunkCandidate]) -> np.ndarray:
    """Compute BM25Okapi relevance scores over pre-authorized candidate texts."""
    query_tokens = tokenize_for_bm25(query)
    if not query_tokens:
        return np.zeros(len(candidates), dtype=np.float32)

    corpus_tokens = [tokenize_for_bm25(c.content) for c in candidates]
    # Guard against all-empty tokenized corpus.
    if not any(corpus_tokens):
        return np.zeros(len(candidates), dtype=np.float32)

    bm25 = BM25Okapi(corpus_tokens)
    raw = np.asarray(bm25.get_scores(query_tokens), dtype=np.float32)
    return np.maximum(0.0, raw)
