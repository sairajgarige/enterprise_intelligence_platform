# System Architecture

## Overview

The **Enterprise Intelligence & Autonomous AI Platform** follows a layered, modular monorepo architecture designed for clean separation of concerns between presentation, API orchestration, persistence, infrastructure, and future AI/ML compute engines.

```mermaid
flowchart LR
    User["Enterprise User"] --> FE["Frontend (React + TypeScript + Vite)"]
    FE -->|REST / Axios| API["Backend API (FastAPI /api/v1)"]
    API --> MW["Request Context & Logging Middleware"]
    MW --> SVC["Service Layer"]
    SVC --> DB[("PostgreSQL 16 + pgvector")]
    SVC --> REDIS[("Redis 7 Cache / Broker")]

    API -.->|"Planned"| AI["ai_engine (RAG / LangGraph)"]
    API -.->|"Planned"| ML["ml_engine (PyTorch / Sklearn / SHAP)"]
    API -.->|"Planned"| NLP["nlp_engine (Transformers / Embeddings)"]
    API -.->|"Planned"| DE["data_engineering (ETL / Validation)"]

    PROM["Prometheus (Scaffold)"] -.-> API
```

## Layer Responsibilities

### 1. Frontend (`frontend/`)
- Built with React 18, TypeScript (strict mode), Vite, Tailwind CSS, React Router, Axios, and Recharts.
- Provides a responsive enterprise dashboard layout with navigation across future domain workspaces.
- Displays **real live telemetry** fetched from `/api/v1/health` and `/api/v1/system/info`. Planned AI/ML workspaces explicitly avoid synthetic data.

### 2. Backend (`backend/app/`)
- **`core/config.py`**: Typed `pydantic-settings` configuration with production secret validation and safe dialect introspection.
- **`core/logging.py`**: Correlation `request_id` context propagation supporting structured JSON logs (`python-json-logger`) or human-readable console logs.
- **`core/middleware.py`**: Injects `X-Request-ID` and `X-Process-Time-Ms` headers and logs request outcomes.
- **`core/exceptions.py`**: Domain exception hierarchy (`AppException`, `NotFoundError`, `ConflictError`, `BadRequestError`, `ServiceUnavailableError`) and centralized JSON error handlers preventing leakage of raw SQL or stack traces.
- **`db/`**: SQLAlchemy 2.0 declarative base with deterministic constraint naming conventions and pooled session lifecycle management.
- **`models/`**: Multi-tenant relational schema covering organizations, users, documents, conversations, messages, model registry, predictions, workflow executions, and audit logs.
- **`schemas/`**: Pydantic v2 request/response contracts.
- **`services/`**: Health verification and future domain service orchestration.
- **`api/v1/`**: Versioned FastAPI routers (`/api/v1/health`, `/api/v1/system`).

### 3. AI / ML / NLP / Data Packages
Reserved as independent top-level Python packages to enforce strict dependency boundaries and avoid bloating the FastAPI request layer:
- `ai_engine/`: LLM provider adapters, prompt versioning, RAG retrieval pipelines, LangGraph agents.
- `ml_engine/`: Training pipelines, versioned inference, SHAP explainability, anomaly detection, evaluation.
- `nlp_engine/`: Text preprocessing, dense embeddings, Hugging Face pipelines.
- `data_engineering/`: Ingestion connectors, validation, ETL pipelines, dataset cache.

### 4. Infrastructure (`infrastructure/`, `docker-compose.yml`)
- Multi-stage Dockerfiles for both backend (non-root user) and frontend (Nginx static serving + `/api/` reverse proxy).
- `pgvector/pgvector:pg16` PostgreSQL container initialized with `pgcrypto` and `vector` extensions.
- Redis 7 container configured with append-only persistence.
- Prometheus scrape configuration scaffold prepared for later observability instrumentation.

## Security Architecture (Phases 1 & 2)
- **Password hashing**: Argon2id (`argon2-cffi`) with transparent rehash detection on login and complexity enforcement.
- **Access & refresh tokens**: Short-lived signed JWT access tokens (`sub`, `org_id`, `role`, `tv`, `jti`, `iss`, `exp`) paired with opaque CSPRNG refresh tokens stored strictly as SHA-256 hashes. Refresh-token rotation includes **family-based reuse detection**, revoking the entire token family on replay.
- **Immediate revocation**: Incrementing `users.token_version` on password reset, password change, role change, deactivation, or logout-all immediately invalidates outstanding access tokens.
- **RBAC**: 6 enterprise roles mapped to granular backend permissions enforced by `require_permissions(...)` dependencies. Frontend visibility checks are convenience only.
- **Tenant isolation**: `enforce_org_isolation(...)` guards every organization-scoped query/mutation, rejecting cross-organization access with `403 Forbidden` and writing a `denied` audit log entry.
- **Rate limiting**: Sliding-window limiter using Redis when reachable with automatic thread-safe in-memory fallback.
- **Production guards**: Config validation rejects empty/placeholder `SECRET_KEY`, `EXPOSE_DEV_TOKENS=true`, or `COOKIE_SECURE=false` in production mode.
- **No hardcoded secrets**; Nginx applies baseline security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
