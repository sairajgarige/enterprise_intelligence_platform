"""Add document RBAC/processing fields and document_chunks vector table.

Revision ID: 20261225_0003
Revises: 20261225_0002
Create Date: 2026-12-25
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20261225_0003"
down_revision: str | None = "20261225_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

try:
    from pgvector.sqlalchemy import Vector

    EMBEDDING_TYPE = sa.JSON().with_variant(Vector(384), "postgresql")
except ImportError:
    EMBEDDING_TYPE = sa.JSON()


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    with op.batch_alter_table("documents") as batch_op:
        batch_op.add_column(
            sa.Column("allowed_roles", JSON_TYPE, nullable=False, server_default="[]")
        )
        batch_op.add_column(sa.Column("error_message", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index("ix_documents_org_checksum", ["organization_id", "checksum_sha256"])

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("document_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("embedding", EMBEDDING_TYPE, nullable=True),
        sa.Column("embedding_model", sa.String(length=150), nullable=True),
        sa.Column("allowed_roles", JSON_TYPE, nullable=False),
        sa.Column("metadata_json", JSON_TYPE, nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            name="fk_document_chunks_document_id_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_document_chunks_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document_chunks"),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_chunk_doc_index"),
    )
    op.create_index("ix_document_chunks_created_at", "document_chunks", ["created_at"])
    op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])
    op.create_index("ix_document_chunks_org_doc", "document_chunks", ["organization_id", "document_id"])
    op.create_index("ix_document_chunks_organization_id", "document_chunks", ["organization_id"])

    if bind.dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_document_chunks_embedding_hnsw "
            "ON document_chunks USING hnsw (embedding vector_cosine_ops)"
        )


def downgrade() -> None:
    op.drop_table("document_chunks")
    with op.batch_alter_table("documents") as batch_op:
        batch_op.drop_index("ix_documents_org_checksum")
        batch_op.drop_column("processed_at")
        batch_op.drop_column("error_message")
        batch_op.drop_column("allowed_roles")
