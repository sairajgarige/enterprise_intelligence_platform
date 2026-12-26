# System Architecture

## 1. Design Principles
- **Separation of Concerns**: Strict layering between `frontend/`, `backend/`, `ai_engine/`, `ml_engine/`, `nlp_engine/`, and `data_engineering/`.
- **Zero-Trust Multi-Tenancy**: Every organization-owned query filters by `organization_id` at the SQL/repository layer, never solely in the frontend.
- **Pre-Retrieval Authorization**: RAG filters document chunks by both `organization_id` and `allowed_roles` *before* vector/BM25 scoring and LLM prompt construction.
- **Reproducible AI/ML**: Versioned public datasets (SHA-256 manifests), MLflow experiment tracking, and explicit separation of ML predictions from human-confirmed business values.

## 2. High-Level Component Diagram

```mermaid
flowchart LR
    subgraph Client["Frontend (React 18 + TS + Vite)"]
        UI["Dark-First SaaS Shell<br/>Sidebar • Header • ⌘K Palette"]
        Charts["Recharts Visualizations"]
        AuthCtx["AuthContext (In-Memory JWT)"]
    end

    subgraph API["Backend (FastAPI + Pydantic v2)"]
        MW["RequestContext • AuthContext • RateLimit • CORS"]
        Routers["/api/v1/* (64 paths, 70 ops)<br/>+ /health + /metrics"]
        Services["Domain Services"]
    end

    subgraph Engines["AI / ML / NLP Engines"]
        RAG["Hybrid RAG<br/>MiniLM-L6-v2 + BM25 + TinyBERT"]
        LLM["LLM Adapters<br/>local_hf / openai_compatible / extractive"]
        Agent["LangGraph 5-Node Agent<br/>Allowlist + HITL Approval"]
        ML["ML Engine<br/>XGBoost / RF / ETS / ARIMA / TreeSHAP"]
        NLP["NLP Engine<br/>DistilBERT / LogReg / NMF / NER / FLAN-T5"]
        Anom["Anomaly Detection<br/>Z-Score / IF / LOF / OCSVM / PyTorch AE"]
        DI["Decision Intelligence<br/>Welch Tests / HiGHS LP Optimizer"]
    end

    subgraph Data["Data & Observability"]
        PG[("PostgreSQL 16 + pgvector<br/>(SQLite dev parity)")]
        RD[("Redis 7")]
        OBJ[("Object Storage<br/>Local / S3-Compatible")]
        MLF["MLflow Store"]
        PROM["Prometheus + Grafana"]
    end

    UI --> AuthCtx --> MW --> Routers --> Services
    Services --> RAG --> LLM
    Services --> Agent
    Services --> ML --> MLF
    Services --> NLP
    Services --> Anom
    Services --> DI
    Services --> PG
    Services --> RD
    Services --> OBJ
    Routers --> PROM
```

## 3. Request Lifecycle
1. **CORS & Request Tracing**: `RequestContextMiddleware` attaches a correlation ID and emits Prometheus duration/count metrics.
2. **Authentication Context**: `AuthContextMiddleware` verifies JWT signature, expiry, issuer, and `token_version` (supporting immediate revocation on password change or logout-all).
3. **RBAC Enforcement**: Endpoint dependencies (`require_permissions(...)`) validate granular permissions (`documents:write`, `workflows:execute`, `audit:read`, etc.) strictly on the backend.
4. **Tenant Scoping**: Services call `enforce_org_isolation` and constrain queries to `current_user.organization_id`.
5. **Centralized Exception Handling**: Uniform JSON error envelope `{ "error": { "code", "message", "details" } }` for HTTP, validation, and Starlette exceptions.

## 4. Document Ingestion & Hybrid RAG Pipeline

```mermaid
flowchart LR
    Up["Upload (PDF/DOCX/TXT/CSV/XLSX)"] --> Val["Validate Type, Size, Zip-Bomb, SHA-256 Dedup"]
    Val --> Store["Object Storage (org-scoped URI)"]
    Store --> Extract["Text Extraction + Secret Redaction + Injection Scan"]
    Extract --> Chunk["Boundary-Aware Chunking (configurable size/overlap)"]
    Chunk --> Embed["SentenceTransformers (384-dim vectors)"]
    Embed --> Save["document_chunks (org_id + allowed_roles)"]
    Query["User Query"] --> Filter["Pre-Retrieval Filter (org_id + role)"]
    Filter --> Hybrid["Dense Cosine + BM25 → RRF Fusion"]
    Hybrid --> Rerank["Cross-Encoder Rerank (TinyBERT)"]
    Rerank --> Gen["Grounded LLM + Citation Stripping / Uncertainty Guard"]
```

## 5. Autonomous Agent Graph (LangGraph)

```mermaid
flowchart LR
    A["1. Request Understanding"] --> B["2. Knowledge Retrieval"]
    B --> C["3. Data Analysis"]
    C --> D["4. Reporting"]
    D --> E{"5. Execution Gate<br/>Requires Approval?"}
    E -->|"Yes"| P["Pause: Pending HITL Approval"]
    E -->|"No"| Done["Completed"]
    P -->|"Approved"| Exec["Execute Allowlisted Action (Idempotent)"]
    P -->|"Rejected"| Rej["Rejected (Audit Logged)"]
```

## 6. Storage Abstraction
`backend/app/services/storage_service.py` defines an `ObjectStorage` protocol with two interchangeable implementations:
- **`LocalObjectStorage`** — Tenant-scoped local filesystem storage with path-traversal protection (`local://<org_id>/<uuid>.<ext>`).
- **`S3ObjectStorage`** — `boto3` S3v4 path-style client compatible with S3-compatible providers (`s3://<bucket>/<prefix>/<org_id>/<uuid>.<ext>`), keeping `storage_uri` hidden from API responses.

## 7. Frontend Architecture
- **Design System**: Dark-first charcoal canvas (`#09090B` / `#0C0C10` / `#18181F`), hairline `rgba(255,255,255,0.08)` borders, restrained violet/cyan/emerald/amber/coral accents, `Inter` + `JetBrains Mono`.
- **Reusable Primitives**: `src/components/ui/` (`Button`, `PageHeader`, `Tabs`, `ChartCard`, `EmptyState`, `Modal`, `Skeleton`) and `src/lib/chartTheme.ts` unifying all Recharts visuals.
- **Navigation & UX**: Collapsible grouped sidebar (`Workspace`, `Intelligence`, `Automation`, `Management`), glass-matte breadcrumb topbar, live alerts popover, `⌘K` Command Palette, and toast notifications.
- **Code Splitting**: Vite `manualChunks` separates `react-vendor`, `charts`, and `icons` for fast initial load.
