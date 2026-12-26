# Database Schema & Migrations

The database layer uses **SQLAlchemy 2.0** ORM models with **Alembic** migrations supporting both **PostgreSQL 16 (`pgvector`)** and **SQLite** (local dev/testing). All primary keys are UUIDs with UTC `created_at` / `updated_at` timestamps.

## Entity Relationship Diagram

```mermaid
erDiagram
    organizations ||--o{ users : "has"
    organizations ||--o{ documents : "owns"
    organizations ||--o{ document_chunks : "isolates"
    organizations ||--o{ conversations : "owns"
    organizations ||--o{ predictions : "logs"
    organizations ||--o{ model_registry : "registers"
    organizations ||--o{ workflow_executions : "executes"
    organizations ||--o{ audit_logs : "records"
    organizations ||--o{ organization_invitations : "issues"
    organizations ||--o{ customer_tickets : "owns"
    organizations ||--o{ anomaly_alerts : "tracks"

    documents ||--o{ document_chunks : "split into"
    conversations ||--o{ messages : "contains"
    users ||--o{ refresh_tokens : "holds"
    users ||--o{ password_reset_tokens : "requests"
```

## Core Tables (15 Application Tables + `alembic_version`)

| Table | Key Columns & Purpose |
| --- | --- |
| `organizations` | Tenant root (`slug` unique, `settings` JSON metadata, `is_active`) |
| `users` | `organization_id` FK, unique `email`, Argon2id `hashed_password`, CHECK-constrained 8-role `role`, `token_version` |
| `refresh_tokens` | SHA-256 hashed opaque refresh tokens, `family_id`, `replaced_by_id`, revocation tracking |
| `password_reset_tokens` | Single-use SHA-256 hashed reset tokens with expiry |
| `organization_invitations` | Role-bound pending/accepted/revoked/expired email invitations |
| `documents` | `organization_id`, `checksum_sha256` (org-scoped dedup), `allowed_roles`, `storage_uri` (hidden from API), `status` |
| `document_chunks` | Duplicated `organization_id` + `allowed_roles` for pre-retrieval auth; `embedding` (`Vector(384)` HNSW cosine on Postgres / JSON on SQLite) |
| `conversations` | Org- & user-scoped RAG chat threads |
| `messages` | `role`, `content`, verified `citations` JSON, `latency_ms`, `model_name` |
| `model_registry` | Registered model versions, metrics, artifacts, lifecycle state |
| `predictions` | Task type, input/output payload JSON, confidence score, latency |
| `workflow_executions` | LangGraph workflow state, `workflow_type`, approval status, report & tool activity trace |
| `customer_tickets` | Separates ML `predicted_priority` from human `confirmed_priority`, plus sentiment/category/intent/NER/topic/summary |
| `anomaly_alerts` | Metric name, algorithm, baseline/bounds, score, severity, status, `investigation_notes` JSON |
| `audit_logs` | Append-oriented security & operational trail (`action`, `resource_type`, `outcome`, `ip_address`, `details`) |

## Alembic Migration History (`backend/alembic/versions/`)
| Revision | Summary |
| --- | --- |
| `20261225_0001` | Initial enterprise foundation schema |
| `20261225_0002` | Auth tokens, organization invitations, and RBAC roles |
| `20261225_0003` | `documents` RBAC/status fields + `document_chunks` (`CREATE EXTENSION IF NOT EXISTS vector` + HNSW index on Postgres) |
| `20261225_0004` | `customer_tickets` table for NLP customer intelligence |
| `20261225_0005` | `anomaly_alerts` table for anomaly detection & investigation |
| `20261226_0006` | Adds `hr_manager` and `it_ops_manager` to role CHECK constraints (SQLite & PostgreSQL safe upgrade/downgrade) |

## Migration Commands
```bash
cd backend
alembic upgrade head     # Apply all migrations
alembic current          # Verify current head (20261226_0006)
alembic downgrade -1     # Roll back one revision
```
