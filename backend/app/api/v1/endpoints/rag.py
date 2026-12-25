"""RAG knowledge assistant, hybrid retrieval search, conversations, and evaluation endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_settings,
    get_client_meta,
    get_db_session,
    require_permissions,
)
from app.core.config import Settings
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.rag import (
    ConversationSummaryResponse,
    MessageItemResponse,
    RAGEvalReportResponse,
    RAGEvalRequest,
    RAGQueryRequest,
    RAGQueryResponse,
    RAGSearchRequest,
    RAGSearchResponse,
)
from app.services.rag_service import (
    answer_rag_query,
    delete_conversation,
    evaluate_rag_benchmark,
    get_conversation_messages,
    list_user_conversations,
    search_documents,
)

router = APIRouter(prefix="/rag", tags=["Knowledge & RAG"])


@router.post(
    "/search",
    response_model=RAGSearchResponse,
    summary="Hybrid semantic + BM25 retrieval with optional cross-encoder reranking",
)
def rag_search(
    payload: RAGSearchRequest,
    current_user: User = Depends(require_permissions(Permission.DOCUMENTS_READ)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> RAGSearchResponse:
    return search_documents(
        db=db,
        user=current_user,
        query=payload.query,
        mode=payload.mode,
        top_k=payload.top_k,
        use_reranker=payload.use_reranker,
        settings=settings,
    )


@router.post(
    "/query",
    response_model=RAGQueryResponse,
    summary="Ask a grounded question against authorized organization documents",
)
def rag_query(
    payload: RAGQueryRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.CONVERSATIONS_WRITE)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> RAGQueryResponse:
    ip_address, user_agent = get_client_meta(request)
    return answer_rag_query(
        db=db,
        user=current_user,
        payload=payload,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/conversations",
    response_model=list[ConversationSummaryResponse],
    summary="List caller's organization-scoped conversations",
)
def list_conversations(
    current_user: User = Depends(require_permissions(Permission.CONVERSATIONS_READ)),
    db: Session = Depends(get_db_session),
) -> list[ConversationSummaryResponse]:
    return list_user_conversations(db, current_user)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageItemResponse],
    summary="Get messages and grounded citations for a conversation",
)
def list_conversation_messages(
    conversation_id: uuid.UUID,
    current_user: User = Depends(require_permissions(Permission.CONVERSATIONS_READ)),
    db: Session = Depends(get_db_session),
) -> list[MessageItemResponse]:
    messages = get_conversation_messages(db, current_user, conversation_id)
    return [MessageItemResponse.model_validate(m, from_attributes=True) for m in messages]


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an authorized conversation thread",
)
def remove_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(require_permissions(Permission.CONVERSATIONS_WRITE)),
    db: Session = Depends(get_db_session),
) -> None:
    delete_conversation(db, current_user, conversation_id)


@router.post(
    "/evaluate",
    response_model=RAGEvalReportResponse,
    summary="Evaluate retrieval and grounded generation on the benchmark dataset",
)
def run_rag_evaluation(
    payload: RAGEvalRequest,
    _: User = Depends(require_permissions(Permission.MODELS_READ)),
    settings: Settings = Depends(get_app_settings),
) -> RAGEvalReportResponse:
    return evaluate_rag_benchmark(
        settings=settings,
        k=payload.k,
        mode=payload.mode,
        use_reranker=payload.use_reranker,
    )
