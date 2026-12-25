# Database Design

## Overview

The relational schema is managed with **SQLAlchemy 2.0** and **Alembic** migrations. Every table uses:
- **UUID v4** primary keys (`id`)
- Timezone-aware UTC audit timestamps (`created_at`, `updated_at`)
- Deterministic constraint naming conventions (`pk_`, `fk_`, `uq_`, `ix_`, `ck_`)
- Portable JSON columns: native `JSONB` on PostgreSQL and standard `JSON` on SQLite (for fast isolated test execution)
- Explicit `CHECK` constraints for status/role/stage domains and `ON DELETE` rules preserving audit history

## Entity-Relationship Diagram

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ USERS : "has"
    ORGANIZATIONS ||--o{ DOCUMENTS : "owns"
    ORGANIZATIONS ||--o{ CONVERSATIONS : "scopes"
    ORGANIZATIONS ||--o{ MODEL_REGISTRY : "manages"
    ORGANIZATIONS ||--o{ PREDICTIONS : "records"
    ORGANIZATIONS ||--o{ WORKFLOW_EXECUTIONS : "runs"
    ORGANIZATIONS ||--o{ AUDIT_LOGS : "logs"

    USERS ||--o{ DOCUMENTS : "uploads"
    USERS ||--o{ CONVERSATIONS : "starts"
    USERS ||--o{ MODEL_REGISTRY : "registers"
    USERS ||--o{ PREDICTIONS : "requests"
    USERS ||--o{ WORKFLOW_EXECUTIONS : "triggers"
    USERS ||--o{ AUDIT_LOGS : "performs"

    CONVERSATIONS ||--o{ MESSAGES : "contains"
    MODEL_REGISTRY ||--o{ PREDICTIONS : "produces"
```

## Table Reference

| Table | Purpose | Key Constraints & Indexes |
|-------|---------|---------------------------|
| `organizations` | Multi-tenant boundary | Unique `slug`; indexed `is_active` |
| `users` | Platform accounts & RBAC roles | Unique `email`; FK `organization_id` (`CASCADE`); `token_version` for immediate session revocation; role check (`super_admin`, `org_admin`, `business_manager`, `data_analyst`, `support_manager`, `employee`) |
| `refresh_tokens` | Hashed opaque refresh tokens | Unique `token_hash` (SHA-256); `family_id` for replay reuse detection; `replaced_by_id` rotation link |
| `password_reset_tokens` | Single-use password reset tokens | Unique `token_hash` (SHA-256); `expires_at` and `used_at` enforcement |
| `organization_invitations` | Tenant-scoped member invitations | Unique `token_hash` (SHA-256); status check (`pending`, `accepted`, `revoked`, `expired`); role check (excludes `super_admin`) |
| `documents` | Ingested knowledge base files | FK `organization_id` (`CASCADE`), `uploaded_by_id` (`SET NULL`); `checksum_sha256` index; composite `(organization_id, status)` index; status check |
| `conversations` | Multi-turn AI chat threads | FK `organization_id` (`CASCADE`), `user_id` (`SET NULL`); composite `(organization_id, user_id)` index |
| `messages` | Individual conversation turns | FK `conversation_id` (`CASCADE`); role check (`system`, `user`, `assistant`, `tool`); citations JSONB; composite `(conversation_id, created_at)` index |
| `model_registry` | Versioned ML/DL model metadata | Unique `(organization_id, name, version)`; tracks `framework`, `task_type`, `stage`, `mlflow_run_id`, `dataset_name`, `dataset_license`, `metrics`, `parameters` |
| `predictions` | Auditable inference records | FK `model_id` (`SET NULL`), `organization_id` (`CASCADE`), `requested_by_id` (`SET NULL`); `confidence_score` constrained to `[0.0, 1.0]` |
| `workflow_executions` | AI agent & pipeline execution tracking | FK `organization_id` (`CASCADE`), `triggered_by_id` (`SET NULL`); status check (`pending`, `running`, `completed`, `failed`, `cancelled`) |
| `audit_logs` | Compliance & security event trail | FK `organization_id` (`SET NULL`), `actor_id` (`SET NULL`) so history survives entity deletion; composite `(resource_type, resource_id)` and `(organization_id, created_at)` indexes |

## PostgreSQL Extensions

`infrastructure/docker/postgres/init.sql` enables:
- `pgcrypto` — cryptographic/UUID helpers
- `vector` (`pgvector`) — vector similarity indexing reserved for the RAG phase

## Migrations

Migrations:
- `20261225_0001` (`backend/alembic/versions/20261225_0001_initial_schema.py`) — Initial 9 foundation tables
- `20261225_0002` (`backend/alembic/versions/20261225_0002_auth_and_org_management.py`) — `token_version`, updated 6-role RBAC constraint, `refresh_tokens`, `password_reset_tokens`, and `organization_invitations`

Run migrations from `backend/`:
```bash
alembic upgrade head      # apply all pending migrations
alembic downgrade -1      # roll back the latest migration
alembic current           # inspect current applied revision
```
