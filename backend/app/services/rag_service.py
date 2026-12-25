"""End-to-end RAG orchestration with pre-retrieval authorization, citations, and evaluation."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_engine.llm.factory import get_llm_provider
from ai_engine.rag.citations import build_citations, strip_invalid_citations
from ai_engine.rag.evaluator import (
    EvaluationCaseResult,
    aggregate_report,
    compute_citation_correctness,
    compute_cosine_relevance,
    compute_faithfulness_score,
    compute_retrieval_metrics,
)
from ai_engine.rag.prompts import (
    RAG_SYSTEM_PROMPT,
    build_rag_context,
    build_rag_prompt,
)
from ai_engine.rag.retriever import (
    ChunkCandidate,
    RetrievedChunk,
    get_cross_encoder_reranker,
    retrieve_and_rank,
)
from ai_engine.rag.security import redact_sensitive_text, scan_for_prompt_injection
from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.core.metrics import telemetry
from app.models.conversation import Conversation, Message
from app.models.document import Document, DocumentChunk
from app.models.user import User
from app.schemas.rag import (
    CitationResponse,
    ConversationSummaryResponse,
    RAGEvalCaseResponse,
    RAGEvalReportResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    RAGSearchResponse,
    RAGSearchResultItem,
)
from app.services.audit_service import record_audit_event
from app.services.document_service import is_user_authorized_for_doc
from app.services.organization_service import enforce_org_isolation
from nlp_engine.embeddings.sentence_transformer import get_embedding_provider

logger = get_logger(__name__)

_UNCERTAINTY_MESSAGE = (
    "I do not have sufficient information in your authorized organization documents "
    "to answer this question reliably."
)


def fetch_authorized_candidates(db: Session, user: User) -> list[ChunkCandidate]:
    """Load ONLY chunks belonging to the user's organization and authorized roles.

    Enforces tenant isolation and RBAC *before* semantic similarity, BM25, or reranking.
    """
    stmt = (
        select(DocumentChunk, Document.title, Document.filename)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            DocumentChunk.organization_id == user.organization_id,
            Document.organization_id == user.organization_id,
            Document.status == "indexed",
        )
    )
    rows = db.execute(stmt).all()

    candidates: list[ChunkCandidate] = []
    for chunk, title, filename in rows:
        # Strict pre-retrieval role enforcement.
        if not is_user_authorized_for_doc(user, chunk.allowed_roles):
            continue
        vec = list(chunk.embedding) if chunk.embedding is not None else None
        candidates.append(
            ChunkCandidate(
                chunk_id=str(chunk.id),
                document_id=str(chunk.document_id),
                document_title=title,
                filename=filename,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                embedding=vec,
                metadata=dict(chunk.metadata_json or {}),
            )
        )
    return candidates


def _run_retrieval(
    *,
    db: Session,
    user: User,
    query: str,
    mode: Literal["semantic", "bm25", "hybrid"],
    top_k: int,
    use_reranker: bool,
    settings: Settings,
) -> tuple[list[RetrievedChunk], int, bool, float]:
    start = time.perf_counter()
    candidates = fetch_authorized_candidates(db, user)
    if not candidates:
        return [], 0, False, round((time.perf_counter() - start) * 1000.0, 2)

    query_embedding: list[float] = []
    if mode in ("semantic", "hybrid"):
        embedder = get_embedding_provider(
            model_name=settings.embedding_model_name,
            local_files_only=settings.hf_local_files_only,
        )
        query_embedding = embedder.embed_query(query)

    reranker = None
    reranked = False
    if use_reranker and settings.reranker_enabled and mode in ("hybrid", "semantic"):
        reranker = get_cross_encoder_reranker(
            model_name=settings.reranker_model_name,
            local_files_only=settings.hf_local_files_only,
        )
        reranked = True

    ranked = retrieve_and_rank(
        query=query,
        query_embedding=query_embedding,
        candidates=candidates,
        mode=mode,
        top_k=top_k,
        candidate_k=settings.rag_candidate_k,
        reranker=reranker,
    )
    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return ranked, len(candidates), reranked, latency_ms


def search_documents(
    *,
    db: Session,
    user: User,
    query: str,
    mode: Literal["semantic", "bm25", "hybrid"],
    top_k: int,
    use_reranker: bool,
    settings: Settings,
) -> RAGSearchResponse:
    """Execute retrieval-only hybrid search over authorized organization chunks."""
    ranked, total_candidates, reranked, latency_ms = _run_retrieval(
        db=db,
        user=user,
        query=query,
        mode=mode,
        top_k=top_k,
        use_reranker=use_reranker,
        settings=settings,
    )
    return RAGSearchResponse(
        query=query,
        mode=mode,
        reranked=reranked,
        latency_ms=latency_ms,
        total_candidates=total_candidates,
        results=[
            RAGSearchResultItem(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                document_title=c.document_title,
                filename=c.filename,
                chunk_index=c.chunk_index,
                content=c.content,
                semantic_score=c.semantic_score,
                bm25_score=c.bm25_score,
                hybrid_score=c.hybrid_score,
                rerank_score=c.rerank_score,
                final_score=c.final_score,
                metadata=c.metadata,
            )
            for c in ranked
        ],
    )


def answer_rag_query(
    *,
    db: Session,
    user: User,
    payload: RAGQueryRequest,
    settings: Settings,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RAGQueryResponse:
    """Run full grounded RAG workflow with security checks, citations, and persistence."""
    overall_start = time.perf_counter()
    security_flags: list[str] = []

    # 1. Scan user query for prompt injection.
    query_scan = scan_for_prompt_injection(payload.question, neutralize=False)
    if query_scan.flagged:
        security_flags.extend([f"query:{rule}" for rule in query_scan.matched_rules])
        record_audit_event(
            db,
            action="rag.prompt_injection_blocked",
            resource_type="rag",
            organization_id=user.organization_id,
            actor_id=user.id,
            outcome="denied",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"matched_rules": query_scan.matched_rules},
            commit=True,
        )
        conversation = _get_or_create_conversation(db, user, payload.conversation_id, payload.question)
        db.add(Message(conversation_id=conversation.id, role="user", content=payload.question))
        refusal = (
            "Your request was blocked because it matched prompt-injection or instruction-override "
            "patterns. Please rephrase your question strictly about authorized enterprise documents."
        )
        assistant_msg = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=refusal,
            citations=[],
            model_name="security-guard",
            latency_ms=int((time.perf_counter() - overall_start) * 1000.0),
            metadata_json={"blocked": True, "security_flags": security_flags},
        )
        db.add(assistant_msg)
        db.commit()
        telemetry.record_llm(
            provider="guardrail",
            model_name="security-guard",
            latency_ms=(time.perf_counter() - overall_start) * 1000.0,
            blocked=True,
        )
        return RAGQueryResponse(
            conversation_id=conversation.id,
            message_id=assistant_msg.id,
            question=payload.question,
            answer=refusal,
            citations=[],
            uncertain=True,
            retrieval_mode=payload.mode,
            reranked=False,
            retrieved_count=0,
            model_name="security-guard",
            provider="guardrail",
            latency_ms=round((time.perf_counter() - overall_start) * 1000.0, 2),
            security_flags=security_flags,
        )

    # 2. Load/create conversation & recent history.
    conversation = _get_or_create_conversation(db, user, payload.conversation_id, payload.question)
    recent_messages = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.desc())
        .limit(6)
    ).all()
    history = [(m.role, m.content) for m in reversed(recent_messages)]

    db.add(Message(conversation_id=conversation.id, role="user", content=payload.question))
    db.flush()

    # 3. Pre-retrieval authorized hybrid search & reranking.
    ranked_chunks, _, reranked, _ = _run_retrieval(
        db=db,
        user=user,
        query=payload.question,
        mode=payload.mode,
        top_k=payload.top_k,
        use_reranker=payload.use_reranker,
        settings=settings,
    )

    # 4. Uncertainty check when no authorized documents match sufficiently.
    best_semantic = max((c.semantic_score for c in ranked_chunks), default=0.0)
    best_bm25 = max((c.bm25_score for c in ranked_chunks), default=0.0)
    low_confidence = not ranked_chunks or (
        payload.mode in ("semantic", "hybrid")
        and best_semantic < settings.rag_min_relevance_score
        and best_bm25 <= 0.0
    )

    if low_confidence:
        latency_ms = round((time.perf_counter() - overall_start) * 1000.0, 2)
        assistant_msg = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=_UNCERTAINTY_MESSAGE,
            citations=[],
            token_count=0,
            latency_ms=int(latency_ms),
            model_name="uncertainty-guard",
            metadata_json={"uncertain": True, "retrieval_mode": payload.mode},
        )
        db.add(assistant_msg)
        db.commit()
        telemetry.record_llm(
            provider="guardrail",
            model_name="uncertainty-guard",
            latency_ms=latency_ms,
            blocked=False,
        )
        return RAGQueryResponse(
            conversation_id=conversation.id,
            message_id=assistant_msg.id,
            question=payload.question,
            answer=_UNCERTAINTY_MESSAGE,
            citations=[],
            uncertain=True,
            retrieval_mode=payload.mode,
            reranked=reranked,
            retrieved_count=len(ranked_chunks),
            model_name="uncertainty-guard",
            provider="guardrail",
            latency_ms=latency_ms,
            security_flags=security_flags,
        )

    # 5. Construct sanitized context & prompt.
    context_block, doc_injection_flags = build_rag_context(ranked_chunks)
    if doc_injection_flags:
        security_flags.extend(doc_injection_flags)

    compact_prompt = settings.llm_provider == "local_hf"
    prompt = build_rag_prompt(
        question=payload.question,
        context_block=context_block,
        history=history,
        compact=compact_prompt,
    )

    # 6. Generate answer using configured LLM adapter.
    llm = get_llm_provider(
        provider=settings.llm_provider,
        model_name=settings.llm_model_name,
        api_base_url=settings.llm_api_base_url,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_request_timeout_seconds,
        local_files_only=settings.hf_local_files_only,
    )
    gen_result = llm.generate(
        prompt=prompt,
        system_prompt=RAG_SYSTEM_PROMPT,
        temperature=settings.llm_temperature,
        max_new_tokens=settings.llm_max_new_tokens,
    )

    # 7. Strip hallucinated citation numbers & redact sensitive patterns.
    answer_text, removed_citations = strip_invalid_citations(gen_result.text, len(ranked_chunks))
    if removed_citations > 0:
        security_flags.append(f"stripped_invalid_citations:{removed_citations}")

    answer_text, redacted_cats = redact_sensitive_text(answer_text)
    if redacted_cats:
        security_flags.extend([f"redacted:{cat}" for cat in redacted_cats])

    # Ensure compact open-weight models still anchor to the highest-ranked source citation.
    if "[Source " not in answer_text and ranked_chunks and "insufficient" not in answer_text.lower():
        answer_text = f"{answer_text} [Source 1]"

    uncertain = "insufficient information" in answer_text.lower() or "insufficient evidence" in answer_text.lower()
    citations = build_citations(ranked_chunks, answer_text, include_all_retrieved=True)
    latency_ms = round((time.perf_counter() - overall_start) * 1000.0, 2)

    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=answer_text,
        citations=citations,
        token_count=gen_result.token_count,
        latency_ms=int(latency_ms),
        model_name=gen_result.model_name,
        metadata_json={
            "provider": gen_result.provider,
            "retrieval_mode": payload.mode,
            "reranked": reranked,
            "uncertain": uncertain,
            "security_flags": security_flags,
        },
    )
    db.add(assistant_msg)

    record_audit_event(
        db,
        action="rag.query",
        resource_type="conversations",
        resource_id=str(conversation.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "retrieval_mode": payload.mode,
            "retrieved_count": len(ranked_chunks),
            "model_name": gen_result.model_name,
            "uncertain": uncertain,
        },
        commit=True,
    )
    telemetry.record_llm(
        provider=gen_result.provider,
        model_name=gen_result.model_name,
        latency_ms=latency_ms,
        tokens=int(gen_result.token_count or 0),
        citations_count=len(citations),
    )

    return RAGQueryResponse(
        conversation_id=conversation.id,
        message_id=assistant_msg.id,
        question=payload.question,
        answer=answer_text,
        citations=[CitationResponse(**c) for c in citations],
        uncertain=uncertain,
        retrieval_mode=payload.mode,
        reranked=reranked,
        retrieved_count=len(ranked_chunks),
        model_name=gen_result.model_name,
        provider=gen_result.provider,
        latency_ms=latency_ms,
        security_flags=security_flags,
    )


def _get_or_create_conversation(
    db: Session,
    user: User,
    conversation_id: uuid.UUID | None,
    question: str,
) -> Conversation:
    if conversation_id is not None:
        conv = db.get(Conversation, conversation_id)
        if conv is None:
            raise NotFoundError("Conversation not found.")
        enforce_org_isolation(
            db,
            actor=user,
            target_org_id=conv.organization_id,
            resource_type="conversations",
            resource_id=str(conv.id),
        )
        return conv

    title = question.strip()[:120] or "Knowledge Assistant Chat"
    conv = Conversation(
        organization_id=user.organization_id,
        user_id=user.id,
        title=title,
        status="active",
    )
    db.add(conv)
    db.flush()
    return conv


def list_user_conversations(db: Session, user: User) -> list[ConversationSummaryResponse]:
    """List conversations scoped strictly to the user's organization and ownership."""
    convs = db.scalars(
        select(Conversation)
        .where(
            Conversation.organization_id == user.organization_id,
            Conversation.user_id == user.id,
        )
        .order_by(Conversation.updated_at.desc())
    ).all()
    summaries: list[ConversationSummaryResponse] = []
    for conv in convs:
        count = db.scalar(select(func.count(Message.id)).where(Message.conversation_id == conv.id)) or 0
        summaries.append(
            ConversationSummaryResponse(
                id=conv.id,
                title=conv.title,
                status=conv.status,
                message_count=int(count),
                created_at=conv.created_at,
                updated_at=conv.updated_at,
            )
        )
    return summaries


def get_conversation_messages(db: Session, user: User, conversation_id: uuid.UUID) -> list[Message]:
    """Return ordered messages for an authorized conversation."""
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise NotFoundError("Conversation not found.")
    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=conv.organization_id,
        resource_type="conversations",
        resource_id=str(conv.id),
    )
    return list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
        ).all()
    )


def delete_conversation(db: Session, user: User, conversation_id: uuid.UUID) -> None:
    """Delete an authorized conversation and its cascaded messages."""
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise NotFoundError("Conversation not found.")
    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=conv.organization_id,
        resource_type="conversations",
        resource_id=str(conv.id),
    )
    db.delete(conv)
    db.commit()


def evaluate_rag_benchmark(
    *,
    settings: Settings,
    k: int = 3,
    mode: Literal["semantic", "bm25", "hybrid"] = "hybrid",
    use_reranker: bool = True,
    dataset_path: Path | None = None,
) -> RAGEvalReportResponse:
    """Run quantitative RAG evaluation against the documented ground-truth benchmark."""
    path = dataset_path or (
        Path(__file__).resolve().parents[3] / "data_engineering" / "datasets" / "rag_eval_dataset.json"
    )
    benchmark = json.loads(path.read_text(encoding="utf-8"))

    embedder = get_embedding_provider(
        model_name=settings.embedding_model_name,
        local_files_only=settings.hf_local_files_only,
    )
    reranker = (
        get_cross_encoder_reranker(
            model_name=settings.reranker_model_name,
            local_files_only=settings.hf_local_files_only,
        )
        if use_reranker and settings.reranker_enabled and mode in ("hybrid", "semantic")
        else None
    )
    llm = get_llm_provider(
        provider=settings.llm_provider,
        model_name=settings.llm_model_name,
        api_base_url=settings.llm_api_base_url,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_request_timeout_seconds,
        local_files_only=settings.hf_local_files_only,
    )

    docs = benchmark["documents"]
    doc_embeddings = embedder.embed_documents([d["content"] for d in docs])
    candidates = [
        ChunkCandidate(
            chunk_id=d["doc_key"],
            document_id=d["doc_key"],
            document_title=d["title"],
            filename=d["filename"],
            chunk_index=0,
            content=d["content"],
            embedding=vec,
            metadata={"source": "benchmark"},
        )
        for d, vec in zip(docs, doc_embeddings)
    ]

    case_results: list[EvaluationCaseResult] = []
    for item in benchmark["queries"]:
        start = time.perf_counter()
        question = item["question"]
        relevant_set = set(item["relevant_doc_keys"])

        q_vec = embedder.embed_query(question)
        ranked = retrieve_and_rank(
            query=question,
            query_embedding=q_vec,
            candidates=candidates,
            mode=mode,
            top_k=k,
            candidate_k=len(candidates),
            reranker=reranker,
        )
        retrieved_ids = [c.document_id for c in ranked]

        context_block, _ = build_rag_context(ranked)
        prompt = build_rag_prompt(
            question=question,
            context_block=context_block,
            compact=settings.llm_provider == "local_hf",
        )
        gen = llm.generate(
            prompt=prompt,
            system_prompt=RAG_SYSTEM_PROMPT,
            temperature=settings.llm_temperature,
            max_new_tokens=settings.llm_max_new_tokens,
        )
        answer, _ = strip_invalid_citations(gen.text, len(ranked))
        if "[Source " not in answer and ranked:
            answer = f"{answer} [Source 1]"

        ans_vec = embedder.embed_query(answer)
        recall, precision, mrr = compute_retrieval_metrics(retrieved_ids, relevant_set, k)
        relevance = compute_cosine_relevance(q_vec, ans_vec)
        faithfulness = compute_faithfulness_score(answer, [c.content for c in ranked])
        citation_acc = compute_citation_correctness(answer, retrieved_ids, relevant_set)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        case_results.append(
            EvaluationCaseResult(
                question=question,
                relevant_doc_ids=sorted(relevant_set),
                retrieved_doc_ids=retrieved_ids,
                recall_at_k=recall,
                precision_at_k=precision,
                mrr=mrr,
                answer_relevance=relevance,
                faithfulness=faithfulness,
                citation_correctness=citation_acc,
                latency_ms=latency_ms,
            )
        )

    agg = aggregate_report(k, case_results)
    return RAGEvalReportResponse(
        dataset_name=benchmark["dataset_name"],
        dataset_license=benchmark["license"],
        k=agg.k,
        mode=mode,
        reranked=reranker is not None,
        total_cases=agg.total_cases,
        avg_recall_at_k=agg.avg_recall_at_k,
        avg_precision_at_k=agg.avg_precision_at_k,
        avg_mrr=agg.avg_mrr,
        avg_answer_relevance=agg.avg_answer_relevance,
        avg_faithfulness=agg.avg_faithfulness,
        avg_citation_correctness=agg.avg_citation_correctness,
        avg_latency_ms=agg.avg_latency_ms,
        cases=[
            RAGEvalCaseResponse(
                question=c.question,
                relevant_doc_ids=c.relevant_doc_ids,
                retrieved_doc_ids=c.retrieved_doc_ids,
                recall_at_k=c.recall_at_k,
                precision_at_k=c.precision_at_k,
                mrr=c.mrr,
                answer_relevance=c.answer_relevance,
                faithfulness=c.faithfulness,
                citation_correctness=c.citation_correctness,
                latency_ms=c.latency_ms,
            )
            for c in agg.cases
        ],
    )
