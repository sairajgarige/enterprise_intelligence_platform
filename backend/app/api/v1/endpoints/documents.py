"""Enterprise document upload, status tracking, chunk inspection, and deletion endpoints."""

from __future__ import annotations

import json
import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    Request,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_settings,
    get_client_meta,
    get_db_session,
    require_permissions,
)
from app.core.config import Settings
from app.core.exceptions import BadRequestError
from app.core.permissions import Permission
from app.db.session import get_session_factory
from app.models.document import DocumentChunk
from app.models.user import User
from app.schemas.rag import DocumentChunkResponse, DocumentResponse
from app.services.document_service import (
    create_document_record,
    delete_authorized_document,
    get_authorized_document,
    list_authorized_documents,
    process_document_indexing,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload and queue a document for text extraction, chunking, and embedding",
)
async def upload_document(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    allowed_roles: str | None = Form(
        default=None,
        description="JSON array or comma-separated roles allowed to access this document.",
    ),
    chunk_size: int | None = Form(default=None, ge=100, le=4000),
    chunk_overlap: int | None = Form(default=None, ge=0, le=1000),
    current_user: User = Depends(require_permissions(Permission.DOCUMENTS_WRITE)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> DocumentResponse:
    if not file.filename:
        raise BadRequestError("Uploaded file must include a filename.")

    parsed_roles: list[str] = []
    if allowed_roles and allowed_roles.strip():
        raw = allowed_roles.strip()
        if raw.startswith("["):
            try:
                loaded = json.loads(raw)
                if not isinstance(loaded, list):
                    raise ValueError("allowed_roles must be a JSON list.")
                parsed_roles = [str(r) for r in loaded]
            except Exception as exc:
                raise BadRequestError(f"Invalid allowed_roles JSON: {exc}") from exc
        else:
            parsed_roles = [r.strip() for r in raw.split(",") if r.strip()]

    if chunk_size is not None and chunk_overlap is not None and chunk_overlap >= chunk_size:
        raise BadRequestError("chunk_overlap must be strictly smaller than chunk_size.")

    content = await file.read()
    ip_address, user_agent = get_client_meta(request)

    document = create_document_record(
        db,
        user=current_user,
        filename=file.filename,
        content=content,
        title=title,
        allowed_roles=parsed_roles,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    background_tasks.add_task(
        process_document_indexing,
        session_factory=get_session_factory(),
        document_id=document.id,
        settings=settings,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return DocumentResponse.model_validate(document, from_attributes=True)


@router.get(
    "",
    response_model=list[DocumentResponse],
    summary="List authorized documents in the caller's organization",
)
def list_documents(
    current_user: User = Depends(require_permissions(Permission.DOCUMENTS_READ)),
    db: Session = Depends(get_db_session),
) -> list[DocumentResponse]:
    docs = list_authorized_documents(db, current_user)
    return [DocumentResponse.model_validate(doc, from_attributes=True) for doc in docs]


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Retrieve document metadata and processing status",
)
def get_document(
    document_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.DOCUMENTS_READ)),
    db: Session = Depends(get_db_session),
) -> DocumentResponse:
    ip_address, user_agent = get_client_meta(request)
    doc = get_authorized_document(
        db,
        user=current_user,
        document_id=document_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return DocumentResponse.model_validate(doc, from_attributes=True)


@router.get(
    "/{document_id}/chunks",
    response_model=list[DocumentChunkResponse],
    summary="Inspect extracted chunks for an authorized document",
)
def get_document_chunks(
    document_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.DOCUMENTS_READ)),
    db: Session = Depends(get_db_session),
) -> list[DocumentChunkResponse]:
    ip_address, user_agent = get_client_meta(request)
    doc = get_authorized_document(
        db,
        user=current_user,
        document_id=document_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    chunks = db.scalars(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id == doc.id,
            DocumentChunk.organization_id == current_user.organization_id,
        )
        .order_by(DocumentChunk.chunk_index.asc())
    ).all()
    return [
        DocumentChunkResponse(
            id=c.id,
            document_id=c.document_id,
            chunk_index=c.chunk_index,
            content=c.content,
            char_count=c.char_count,
            token_count=c.token_count,
            embedding_model=c.embedding_model,
            has_embedding=c.embedding is not None,
            allowed_roles=list(c.allowed_roles or []),
            metadata_json=dict(c.metadata_json or {}),
        )
        for c in chunks
    ]


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an authorized document, its chunks, and stored file",
)
def delete_document(
    document_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.DOCUMENTS_WRITE)),
    settings: Settings = Depends(get_app_settings),
    db: Session = Depends(get_db_session),
) -> None:
    ip_address, user_agent = get_client_meta(request)
    delete_authorized_document(
        db,
        user=current_user,
        document_id=document_id,
        settings=settings,
        ip_address=ip_address,
        user_agent=user_agent,
    )
