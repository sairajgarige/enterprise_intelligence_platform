"""Unit tests for ORM models, relationships, and relational constraints."""

from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models import (
    AuditLog,
    Conversation,
    Document,
    Message,
    ModelRegistryEntry,
    Organization,
    Prediction,
    User,
    WorkflowExecution,
)


EXPECTED_TABLES = {
    "organizations",
    "users",
    "documents",
    "conversations",
    "messages",
    "model_registry",
    "predictions",
    "workflow_executions",
    "audit_logs",
    "refresh_tokens",
    "password_reset_tokens",
    "organization_invitations",
    "document_chunks",
    "customer_tickets",
    "anomaly_alerts",
}


def test_metadata_registers_all_foundation_tables() -> None:
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables.keys()))


def test_full_entity_relationships(db_session: Session) -> None:
    org = Organization(name="Acme AI", slug="acme-ai", settings={"region": "us-east"})
    db_session.add(org)
    db_session.flush()

    user = User(
        organization_id=org.id,
        email="engineer@acme.example",
        full_name="ML Engineer",
        hashed_password="hashed-value-placeholder-for-test",
        role="data_analyst",
    )
    db_session.add(user)
    db_session.flush()

    doc = Document(
        organization_id=org.id,
        uploaded_by_id=user.id,
        title="Operations Runbook",
        filename="runbook.pdf",
        mime_type="application/pdf",
        size_bytes=2048,
        storage_uri="s3://bucket/acme-ai/runbook.pdf",
        checksum_sha256="a" * 64,
        status="uploaded",
    )
    conversation = Conversation(
        organization_id=org.id,
        user_id=user.id,
        title="Incident Triage",
    )
    model_entry = ModelRegistryEntry(
        organization_id=org.id,
        created_by_id=user.id,
        name="anomaly-detector",
        version="1.0.0",
        task_type="anomaly_detection",
        framework="scikit-learn",
        stage="development",
        metrics={"f1": 0.0},
    )
    workflow = WorkflowExecution(
        organization_id=org.id,
        triggered_by_id=user.id,
        workflow_name="root-cause-analysis",
        workflow_type="agent_graph",
        status="pending",
    )
    audit = AuditLog(
        organization_id=org.id,
        actor_id=user.id,
        action="model.registered",
        resource_type="model_registry",
        resource_id="anomaly-detector:1.0.0",
        outcome="success",
    )
    db_session.add_all([doc, conversation, model_entry, workflow, audit])
    db_session.flush()

    msg = Message(
        conversation_id=conversation.id,
        role="user",
        content="Investigate latency spike.",
    )
    prediction = Prediction(
        organization_id=org.id,
        model_id=model_entry.id,
        requested_by_id=user.id,
        task_type="anomaly_detection",
        input_payload={"latency_ms": 420},
        output_payload={"is_anomaly": True},
        confidence_score=0.92,
    )
    db_session.add_all([msg, prediction])
    db_session.commit()

    assert len(org.users) == 1
    assert len(conversation.messages) == 1
    assert model_entry.predictions[0].confidence_score == pytest.approx(0.92)
    assert audit.organization_id == org.id


def test_invalid_user_role_rejected(db_session: Session) -> None:
    org = Organization(name="Role Test Org", slug="role-test-org")
    db_session.add(org)
    db_session.flush()

    bad_user = User(
        organization_id=org.id,
        email="bad@example.com",
        full_name="Invalid Role User",
        hashed_password="hash",
        role="nonexistent_role",
    )
    db_session.add(bad_user)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_audit_log_survives_org_deletion(db_session: Session) -> None:
    org = Organization(name="Ephemeral Org", slug="ephemeral-org")
    db_session.add(org)
    db_session.flush()

    audit = AuditLog(
        organization_id=org.id,
        action="org.created",
        resource_type="organizations",
        resource_id=str(org.id),
        outcome="success",
    )
    db_session.add(audit)
    db_session.commit()
    audit_id = audit.id

    db_session.delete(org)
    db_session.commit()

    persisted_audit = db_session.get(AuditLog, audit_id)
    assert persisted_audit is not None
    assert persisted_audit.organization_id is None
