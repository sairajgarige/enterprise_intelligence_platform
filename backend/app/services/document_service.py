"""Document ingestion, validation, deduplication, RBAC filtering, and background indexing."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from ai_engine.rag.security import redact_sensitive_text, scan_for_prompt_injection
from app.core.config import Settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.core.permissions import Role
from app.models.document import Document, DocumentChunk
from app.models.user import User
from app.services.audit_service import record_audit_event
from app.services.organization_service import enforce_org_isolation
from app.services.storage_service import get_object_storage
from nlp_engine.embeddings.sentence_transformer import get_embedding_provider
from nlp_engine.preprocessing.chunker import chunk_sections
from nlp_engine.preprocessing.extractors import (
    SUPPORTED_EXTENSIONS,
    DocumentValidationError,
    extract_document_content,
    validate_upload_bytes,
)

logger = get_logger(__name__)

_ADMIN_ROLES = {Role.SUPER_ADMIN.value, Role.ORG_ADMIN.value}


def is_user_authorized_for_doc(user: User, allowed_roles: list[str] | None) -> bool:
    """Return True if the user's role may read a document with `allowed_roles`."""
    if user.role in _ADMIN_ROLES:
        return True
    if not allowed_roles:
        # Empty list means accessible to every authenticated role in the organization.
        return True
    return user.role in allowed_roles


def normalize_allowed_roles(raw_roles: list[str] | None) -> list[str]:
    """Validate role names supplied during document upload."""
    if not raw_roles:
        return []
    valid = {r.value for r in Role}
    cleaned: list[str] = []
    for role in raw_roles:
        val = role.strip().lower()
        if not val:
            continue
        if val not in valid:
            raise BadRequestError(f"Invalid role '{role}' in allowed_roles.")
        if val not in cleaned:
            cleaned.append(val)
    return cleaned


def create_document_record(
    db: Session,
    *,
    user: User,
    filename: str,
    content: bytes,
    title: str | None,
    allowed_roles: list[str] | None,
    settings: Settings,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Document:
    """Validate upload, detect per-org duplicates, store bytes, and persist initial record."""
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    try:
        ext = validate_upload_bytes(filename, content, max_bytes)
    except DocumentValidationError as exc:
        raise BadRequestError(str(exc)) from exc

    roles = normalize_allowed_roles(allowed_roles)
    storage = get_object_storage(settings)
    checksum = storage.compute_sha256(content)

    # Duplicate detection strictly scoped within the same organization.
    duplicate = db.scalar(
        select(Document).where(
            Document.organization_id == user.organization_id,
            Document.checksum_sha256 == checksum,
        )
    )
    if duplicate is not None:
        raise ConflictError(
            f"Duplicate document already exists in this organization: '{duplicate.title}'."
        )

    storage_uri, _ = storage.save_document(
        organization_id=user.organization_id,
        extension=ext,
        content=content,
    )
    clean_title = (title or filename).strip()[:300] or "Untitled Document"
    document = Document(
        organization_id=user.organization_id,
        uploaded_by_id=user.id,
        title=clean_title,
        filename=filename[:255],
        mime_type=SUPPORTED_EXTENSIONS[ext],
        size_bytes=len(content),
        storage_uri=storage_uri,
        checksum_sha256=checksum,
        status="uploaded",
        chunk_count=0,
        allowed_roles=roles,
        metadata_json={},
    )
    db.add(document)
    db.flush()

    record_audit_event(
        db,
        action="document.uploaded",
        resource_type="documents",
        resource_id=str(document.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"filename": document.filename, "size_bytes": document.size_bytes, "allowed_roles": roles},
        commit=True,
    )
    return document


def process_document_indexing(
    *,
    session_factory: sessionmaker[Session],
    document_id: uuid.UUID,
    settings: Settings,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> None:
    """Background worker extracting text, chunking, embedding, and storing vectors."""
    effective_chunk_size = chunk_size or settings.default_chunk_size
    effective_overlap = chunk_overlap if chunk_overlap is not None else settings.default_chunk_overlap
    storage = get_object_storage(settings)

    with session_factory() as db:
        document = db.get(Document, document_id)
        if document is None:
            return

        document.status = "processing"
        document.error_message = None
        db.commit()

        temp_file_to_clean = None
        try:
            file_path = storage.resolve_path(document.storage_uri)
            if document.storage_uri.startswith("s3://"):
                temp_file_to_clean = file_path
            extraction = extract_document_content(file_path)
            if not extraction.sections:
                raise DocumentValidationError("No readable text content found in the document.")

            chunks = chunk_sections(
                extraction.sections,
                chunk_size=effective_chunk_size,
                chunk_overlap=effective_overlap,
                base_metadata={
                    "filename": document.filename,
                    "title": document.title,
                    "format": extraction.metadata.get("format"),
                },
            )
            if not chunks:
                raise DocumentValidationError("Document yielded zero text chunks after cleaning.")

            # Scan and redact sensitive secrets before indexing into vector storage.
            injection_flagged_chunks = 0
            sanitized_texts: list[str] = []
            redaction_labels: set[str] = set()
            for chunk in chunks:
                scan = scan_for_prompt_injection(chunk.content, neutralize=False)
                if scan.flagged:
                    injection_flagged_chunks += 1
                    chunk.metadata["injection_warning"] = scan.matched_rules
                redacted_content, labels = redact_sensitive_text(chunk.content)
                if labels:
                    redaction_labels.update(labels)
                    chunk.content = redacted_content
                    chunk.metadata["redacted"] = labels
                sanitized_texts.append(chunk.content)

            embedder = get_embedding_provider(
                model_name=settings.embedding_model_name,
                local_files_only=settings.hf_local_files_only,
            )
            embeddings = embedder.embed_documents(sanitized_texts)

            # Clear prior chunks if re-indexing.
            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))

            for chunk, vector in zip(chunks, embeddings):
                db.add(
                    DocumentChunk(
                        document_id=document.id,
                        organization_id=document.organization_id,
                        chunk_index=chunk.chunk_index,
                        content=chunk.content,
                        char_count=chunk.char_count,
                        token_count=chunk.token_count,
                        embedding=vector,
                        embedding_model=embedder.model_name,
                        allowed_roles=list(document.allowed_roles or []),
                        metadata_json=chunk.metadata,
                    )
                )

            document.status = "indexed"
            document.chunk_count = len(chunks)
            document.processed_at = datetime.now(timezone.utc)
            document.metadata_json = {
                **extraction.metadata,
                "chunk_size": effective_chunk_size,
                "chunk_overlap": effective_overlap,
                "embedding_model": embedder.model_name,
                "injection_flagged_chunks": injection_flagged_chunks,
                "redacted_categories": sorted(redaction_labels),
            }
            record_audit_event(
                db,
                action="document.indexed",
                resource_type="documents",
                resource_id=str(document.id),
                organization_id=document.organization_id,
                details={
                    "chunk_count": len(chunks),
                    "embedding_model": embedder.model_name,
                    "injection_flagged_chunks": injection_flagged_chunks,
                },
                commit=True,
            )
            logger.info("Indexed document %s (%d chunks)", document.id, len(chunks))
        except Exception as exc:
            logger.exception("Document indexing failed for %s: %s", document_id, exc)
            db.rollback()
            doc_retry = db.get(Document, document_id)
            if doc_retry is not None:
                doc_retry.status = "failed"
                doc_retry.error_message = str(exc)[:1000]
                record_audit_event(
                    db,
                    action="document.index_failed",
                    resource_type="documents",
                    resource_id=str(document_id),
                    organization_id=doc_retry.organization_id,
                    outcome="failure",
                    details={"error": str(exc)[:500]},
                    commit=True,
                )
        finally:
            if temp_file_to_clean is not None and temp_file_to_clean.exists():
                temp_file_to_clean.unlink(missing_ok=True)


def list_authorized_documents(db: Session, user: User) -> list[Document]:
    """List documents owned by the user's organization that the user's role may read."""
    docs = db.scalars(
        select(Document)
        .where(Document.organization_id == user.organization_id)
        .order_by(Document.created_at.desc())
    ).all()
    return [doc for doc in docs if is_user_authorized_for_doc(user, doc.allowed_roles)]


def get_authorized_document(
    db: Session,
    *,
    user: User,
    document_id: uuid.UUID,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> Document:
    """Fetch a single document enforcing tenant isolation and document-level RBAC."""
    document = db.get(Document, document_id)
    if document is None:
        raise NotFoundError("Document not found.")

    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=document.organization_id,
        resource_type="documents",
        resource_id=str(document.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    if not is_user_authorized_for_doc(user, document.allowed_roles):
        record_audit_event(
            db,
            action="access.denied",
            resource_type="documents",
            resource_id=str(document.id),
            organization_id=user.organization_id,
            actor_id=user.id,
            outcome="denied",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "role_not_permitted", "role": user.role},
            commit=True,
        )
        raise ForbiddenError("Your role does not have access to this document.")
    return document


def delete_authorized_document(
    db: Session,
    *,
    user: User,
    document_id: uuid.UUID,
    settings: Settings,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Delete a document record, cascaded chunks, and physical file."""
    document = get_authorized_document(
        db,
        user=user,
        document_id=document_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    storage_uri = document.storage_uri
    filename = document.filename
    org_id = document.organization_id

    db.delete(document)
    record_audit_event(
        db,
        action="document.deleted",
        resource_type="documents",
        resource_id=str(document_id),
        organization_id=org_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"filename": filename},
        commit=True,
    )
    get_object_storage(settings).delete_document(storage_uri)
