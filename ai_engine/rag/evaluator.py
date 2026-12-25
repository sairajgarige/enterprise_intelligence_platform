"""Quantitative RAG evaluation metrics: Recall@K, Precision@K, MRR, relevance, faithfulness."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ai_engine.rag.citations import extract_valid_citation_indices

_WORD_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = frozenset(
    {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "can", "will", "should", "into", "about",
        "what", "when", "where", "which", "who", "how", "does", "did", "been", "being",
    }
)


def _content_tokens(text: str) -> set[str]:
    return {t for t in _WORD_RE.findall(text.lower()) if t not in _STOPWORDS}


@dataclass
class EvaluationCaseResult:
    """Per-query RAG evaluation metrics."""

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
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationReport:
    """Aggregated metrics across a ground-truth evaluation dataset."""

    k: int
    total_cases: int
    avg_recall_at_k: float
    avg_precision_at_k: float
    avg_mrr: float
    avg_answer_relevance: float
    avg_faithfulness: float
    avg_citation_correctness: float
    avg_latency_ms: float
    cases: list[EvaluationCaseResult]


def compute_retrieval_metrics(
    retrieved_doc_ids: list[str],
    relevant_doc_ids: set[str],
    k: int,
) -> tuple[float, float, float]:
    """Compute `(Recall@K, Precision@K, MRR)` over top-K retrieved document IDs."""
    top_k = retrieved_doc_ids[:k]
    if not relevant_doc_ids:
        return 0.0, 0.0, 0.0

    seen_relevant: set[str] = set()
    relevant_hits = 0
    rr = 0.0
    for rank, doc_id in enumerate(top_k, start=1):
        if doc_id in relevant_doc_ids:
            relevant_hits += 1
            seen_relevant.add(doc_id)
            if rr == 0.0:
                rr = 1.0 / rank

    recall = len(seen_relevant) / len(relevant_doc_ids)
    precision = relevant_hits / max(1, len(top_k))
    return round(recall, 4), round(precision, 4), round(rr, 4)


def compute_faithfulness_score(answer: str, context_texts: list[str]) -> float:
    """Estimate faithfulness as fraction of answer content tokens grounded in context."""
    answer_tokens = _content_tokens(answer)
    if not answer_tokens:
        return 0.0
    context_tokens: set[str] = set()
    for text in context_texts:
        context_tokens.update(_content_tokens(text))
    if not context_tokens:
        return 0.0
    overlap = len(answer_tokens & context_tokens)
    return round(overlap / len(answer_tokens), 4)


def compute_citation_correctness(
    answer: str,
    retrieved_doc_ids: list[str],
    relevant_doc_ids: set[str],
) -> float:
    """Verify cited `[Source N]` indices exist and map to ground-truth relevant docs."""
    indices = extract_valid_citation_indices(answer, len(retrieved_doc_ids))
    if not indices:
        return 0.0
    hits = sum(1 for idx in indices if retrieved_doc_ids[idx - 1] in relevant_doc_ids)
    return round(hits / len(indices), 4)


def compute_cosine_relevance(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute bounded cosine similarity between two embedding vectors."""
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return round(max(0.0, float(np.dot(a, b) / denom)), 4)


def aggregate_report(k: int, case_results: list[EvaluationCaseResult]) -> EvaluationReport:
    """Compute mean evaluation metrics across all evaluated cases."""
    n = max(1, len(case_results))
    return EvaluationReport(
        k=k,
        total_cases=len(case_results),
        avg_recall_at_k=round(sum(c.recall_at_k for c in case_results) / n, 4),
        avg_precision_at_k=round(sum(c.precision_at_k for c in case_results) / n, 4),
        avg_mrr=round(sum(c.mrr for c in case_results) / n, 4),
        avg_answer_relevance=round(sum(c.answer_relevance for c in case_results) / n, 4),
        avg_faithfulness=round(sum(c.faithfulness for c in case_results) / n, 4),
        avg_citation_correctness=round(sum(c.citation_correctness for c in case_results) / n, 4),
        avg_latency_ms=round(sum(c.latency_ms for c in case_results) / n, 2),
        cases=case_results,
    )
