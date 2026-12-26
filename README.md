# Enterprise Intelligence & Autonomous AI Platform

A full-stack, multi-tenant enterprise AI SaaS platform that unifies **Retrieval-Augmented Generation (RAG)**, **Predictive Machine Learning**, **Customer Intelligence & NLP**, **Operational Anomaly Detection**, **Stateful LangGraph AI Agents with Human Approval**, **Root Cause Analysis**, **Decision Intelligence (Linear Programming)**, and **MLOps Monitoring** behind a refined dark-first React interface and hardened FastAPI backend.

> **Engineering Standard:** Zero fabricated AI outputs, zero hardcoded analytics, zero mock predictions. Every ML, NLP, RAG, and anomaly benchmark is trained and evaluated on documented public datasets with SHA-256 versioning and MLflow tracking.

---

## Problem Statement

Modern enterprises scatter operational knowledge across PDFs, spreadsheets, support tickets, databases, and telemetry dashboards. Teams struggle with:
- **Fragmented intelligence** across siloed BI, ticketing, and ML tools.
- **Unverifiable AI chatbots** that hallucinate citations or leak cross-department documents.
- **Weak multi-tenant governance** where role permissions are enforced only in the UI.
- **Disconnected analytics** that report metrics without explainability, root-cause rigor, or resource optimization.

## Solution

This platform provides a single **tenant-isolated, RBAC-governed enterprise control plane** where every database query, vector retrieval call, prediction, and autonomous agent action is authorized server-side:

- **Grounded Hybrid RAG** (Dense `all-MiniLM-L6-v2` + BM25 + cross-encoder reranking + inline citation verification).
- **Real ML & Explainability** (XGBoost, Random Forest, Gradient Boosting, ETS, ARIMA with exact TreeSHAP).
- **Customer NLP Engine** (DistilBERT SST-2 sentiment, 6-class category, priority triage separated from ML prediction, 27-intent classification, NER, NMF topics, FLAN-T5 summarization).
- **Anomaly Detection** (Rolling Z-Score, Isolation Forest, LOF, One-Class SVM, PyTorch Autoencoder benchmarked on Numenta NAB AWS CloudWatch data).
- **Autonomous AI Agents** (LangGraph 5-node orchestrator with tool allowlists, timeouts, and mandatory human-in-the-loop approval gates).
- **Decision Intelligence & RCA** (Pearson/Spearman correlations, Welch t-tests, explicit correlation-vs-causation hierarchy, HiGHS Linear Programming staffing optimizer).
- **Dark-First Enterprise SaaS UI** (Linear/Vercel-inspired design system, collapsible sidebar, `⌘K` command palette, Recharts visualizations, role-specific dashboards).

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, TypeScript, Vite 6, Tailwind CSS 3, React Router 6, Axios, Recharts, Lucide Icons |
| **Backend** | Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic (6 migrations) |
| **Security & Auth** | Argon2id (`argon2-cffi`), JWT (`PyJWT`), opaque rotating refresh tokens with reuse detection, 8-role RBAC, Redis/in-memory rate limiting |
| **AI & Agents** | LangGraph, Hugging Face Transformers (`google/flan-t5-base`, `distilbert`), Sentence Transformers (`all-MiniLM-L6-v2`), Cross-Encoder (`ms-marco-TinyBERT-L-2-v2`), `rank-bm25` |
| **ML & Analytics** | PyTorch, Scikit-learn, XGBoost, Statsmodels, SciPy (`linprog` HiGHS), SHAP, MLflow |
| **Data & Storage** | PostgreSQL 16 + `pgvector` (HNSW cosine index), SQLite dev parity, Redis 7, Local / S3-compatible object storage (`boto3`) |
| **Observability & DevOps** | Docker, Docker Compose, Prometheus, Grafana, GitHub Actions CI, structured JSON logging |

---

## System Architecture

```mermaid
flowchart TB
    User["Browser Client (React 18 + TS + Tailwind)"] -->|"HTTPS / JWT + HttpOnly Refresh Cookie"| API["FastAPI API Gateway (/api/v1)"]
    API --> MW["Middleware: Request ID, AuthContext, Rate Limit, CORS"]
    MW --> Services["Domain Services + 8-Role RBAC + Tenant Isolation"]

    Services --> RAG["ai_engine / nlp_engine<br/>Hybrid RAG + Reranker + LLM + Citations"]
    Services --> Agents["ai_engine/agents<br/>LangGraph 5-Node Orchestrator + HITL Gate"]
    Services --> ML["ml_engine<br/>XGBoost / RF / ETS / SHAP / Anomaly / HiGHS LP"]

    Services --> DB[("PostgreSQL 16 + pgvector<br/>(SQLite in local dev)")]
    Services --> Redis[("Redis 7<br/>(Rate Limit / Cache)")]
    Services --> Obj[("Object Storage<br/>(Local / S3-Compatible)")]

    ML --> MLflow["MLflow Tracking Store"]
    API --> Prom["Prometheus (/metrics)"]
    Prom --> Graf["Grafana Dashboards"]
```

For full architectural details, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Core Modules

1. **Overview Command Center** — Live system health, 6 organization-scoped KPIs, API latency telemetry, sentiment/category charts, champion model table, and recent audit activity.
2. **AI Assistant (RAG)** — Spacious 3-pane workspace with threads rail, suggested prompts, retrieval mode switcher (`hybrid` / `semantic` / `bm25`), reranker toggle, inline citation chips, and score inspector.
3. **Knowledge Intelligence** — Drag-and-drop PDF/DOCX/TXT/CSV/XLSX ingestion, SHA-256 deduplication, configurable chunking, per-document RBAC role restrictions, and chunk inspection modal.
4. **Predictive Analytics** — Model comparison cards, out-of-sample forecasting with 95% confidence bands, live inference forms, exact TreeSHAP explanations, and prediction history.
5. **Customer Intelligence (NLP)** — Sentiment, complaint category, predicted vs confirmed priority triage, intent detection, NER, topics, FLAN-T5 summarization, and model benchmarks.
6. **Anomaly Detection** — NAB-calibrated baseline charts, 5-algorithm comparison table, severity/status alert filters, and inline investigation notes.
7. **AI Agents & Workflow Approvals** — Visual 5-node LangGraph execution stepper, tool allowlist audit trace, and human-in-the-loop approval queue.
8. **Root Cause Analysis & Decision Intelligence** — Welch hypothesis tests, explicit correlation vs causation evidence cards, and HiGHS Linear Programming staffing optimizer.
9. **Model Monitoring** — Unified MLflow lineage, dataset provenance, licenses, thresholds, and drift monitoring endpoints.
10. **Administration, Organization & Audit Logs** — User directory, role assignment, invitations, tenant settings, and immutable audit trail.
11. **Built-in Demo Company (Optional, Dev/Staging Only)** — Preconfigured fictional **Nexora Technologies Pvt. Ltd.** (`DEMO DATA`, Hyderabad, 50 employees, 7 role accounts, 19 indexed PDF/XLSX/CSV files, 80 tickets, 6 CPU anomaly alerts). Automatically disabled when `ENVIRONMENT=production`.

---

## Verified Benchmark Highlights

| Domain | Champion / Config | Key Measured Metric |
| --- | --- | --- |
| **Hybrid RAG** (`K=3`, cross-encoder + FLAN-T5) | Dense + BM25 + TinyBERT | `Recall@3 = 1.000`, `MRR = 1.000`, `CitationAcc = 1.000`, `Faithfulness = 0.751` |
| **Business Classification** (UCI #222) | XGBoost | `ROC-AUC = 0.7610`, `Accuracy = 0.8122` |
| **Project Delay Prediction** (UCI #597) | Random Forest | `ROC-AUC = 0.7819`, `F1 = 0.5690` |
| **Productivity Regression** (UCI #597) | Random Forest Regressor | `RMSE = 0.1197`, `MAE = 0.0814` |
| **Sales Forecasting** (U.S. Census) | Exponential Smoothing | `MAPE = 1.10%` |
| **Support Workload Forecast** (NYC 311) | Exponential Smoothing | `MAPE = 14.31%` |
| **Sentiment (Binary pos/neg)** | Multinomial NB / DistilBERT SST-2 | `Macro F1 = 0.8512` / `0.8497` |
| **Intent Detection (27-class)** | Logistic Regression | `Macro F1 = 0.9939` |
| **Anomaly Detection** (NAB AWS CloudWatch) | Isolation Forest / LOF / PyTorch AE | `2/2` anomaly windows detected (AE `FPR = 0.0074`) |

Full dataset sources, licenses, limitations, and metrics are documented in [documentation/MODEL_EVALUATION_REPORT.md](documentation/MODEL_EVALUATION_REPORT.md) and [documentation/DATASET_CATALOG.md](documentation/DATASET_CATALOG.md).

---

## Repository Structure

```text
enterprise-intelligence-platform/
├── frontend/                   # React 18 + TypeScript + Vite + Tailwind + Recharts
│   └── src/
│       ├── api/                # Typed Axios API clients
│       ├── components/         # Shell, Sidebar, Header, CommandPalette, NexoraRoleDashboard, ui/
│       ├── context/            # AuthContext, ToastContext
│       ├── lib/                # Unified dark chartTheme tokens
│       ├── pages/              # 16 active application views
│       └── types/              # Shared TypeScript interfaces
├── backend/                    # FastAPI + SQLAlchemy 2.0 + Alembic (0001–0006)
│   ├── alembic/versions/       # 6 database migrations (SQLite & PostgreSQL pgvector)
│   ├── app/
│   │   ├── api/v1/endpoints/   # 64 paths / 70 HTTP operations
│   │   ├── core/               # Config, security, 8-role RBAC, rate limiter, Prometheus metrics
│   │   ├── models/             # 15 SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic v2 validation schemas
│   │   └── services/           # Business logic, RAG, ML, NLP, agents, storage abstraction
│   └── scripts/seed_demo.py    # Idempotent Nexora fictional demo seeder
├── ai_engine/                  # LangGraph orchestrator, tool registry, RAG, LLM adapters
├── ml_engine/                  # Classification, regression, forecasting, SHAP, anomaly, RCA, LP, drift
├── nlp_engine/                 # Extractors, chunking, embeddings, NLP pipelines
├── data_engineering/           # Public dataset ingestion, SHA-256 manifests, Nexora demo generator
├── infrastructure/             # Docker, PostgreSQL pgvector init, Prometheus & Grafana configs
├── docs/                       # Portfolio documentation suite
├── documentation/              # Detailed phase & evaluation reports
├── scripts/                    # Operational health-check scripts
├── tests/                      # Unit, integration, ML, RAG, agent, B2 storage, & security tests
└── docker-compose.yml          # Full 7-service local stack
```

---

## Local Installation & Quick Start

See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) for both **Docker Compose** and **no-Docker SQLite** setup.

### Option 1 — Docker Compose (Full Stack)
```bash
cp .env.example .env
# Edit .env and set strong values for SECRET_KEY, POSTGRES_PASSWORD, GRAFANA_ADMIN_PASSWORD
docker compose up --build -d
```
- Frontend: `http://localhost:3000`
- Backend Swagger Docs: `http://localhost:8000/docs`
- MLflow UI: `http://localhost:5000`
- Prometheus: `http://localhost:9090` | Grafana: `http://localhost:3001`

### Option 2 — Local Dev (SQLite, No Docker Required)
```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
export DATABASE_URL="sqlite:///./local_dev.db"   # PowerShell: $env:DATABASE_URL="sqlite:///./local_dev.db"
alembic upgrade head
python scripts/seed_demo.py                      # Optional: load fictional Nexora Demo Company
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm ci
npm run dev
```

---

## Environment Configuration

Copy the placeholder templates — **never commit `.env` files or secrets**:
- Root Compose: [`.env.example`](.env.example)
- Backend: [`backend/.env.example`](backend/.env.example)
- Frontend: [`frontend/.env.example`](frontend/.env.example)

All production safety guards (`SECRET_KEY`, `COOKIE_SECURE=true`, `EXPOSE_DEV_TOKENS=false`, `DEMO_MODE_ENABLED=false`, `STORAGE_BACKEND=s3` requiring `S3_BUCKET`) are enforced by Pydantic validation in `backend/app/core/config.py`.

---

## Testing

```bash
# Backend unit, integration, RBAC, isolation, RAG, ML, NLP, anomaly, agent, storage & security tests
cd backend
PYTHONPATH=.. pytest ../tests/ -v

# Frontend typecheck & production build
cd frontend
npm run typecheck
npm run build
```

---

## Screenshots (Placeholders)

> Add screenshots under `docs/assets/` after capturing your local demo session:
- `docs/assets/overview-dashboard.png` — Executive Dark-First Command Center
- `docs/assets/ai-assistant-rag.png` — Hybrid RAG Assistant with Source Citation Inspector
- `docs/assets/predictive-analytics.png` — Time-Series Forecast & TreeSHAP Attributions
- `docs/assets/anomaly-detection.png` — Operational Anomaly Monitoring Timeline
- `docs/assets/ai-agents-workflows.png` — LangGraph 5-Node Workflow & Human Approval Gate
- `docs/assets/nexora-demo-roles.png` — Role-Specific Nexora Demo Company Dashboards

---

## Documentation Index

| Document | Description |
| --- | --- |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, data flows, and component boundaries |
| [docs/FEATURES.md](docs/FEATURES.md) | Complete module-by-module capability overview |
| [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) | Full inventory of all 64 API paths / 70 HTTP operations |
| [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) | 15-table ERD, `pgvector` indexing, and migration history (`0001`–`0006`) |
| [docs/SECURITY.md](docs/SECURITY.md) | Authentication, 8-role RBAC matrix, tenant isolation, and AI safety |
| [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) | Docker & SQLite installation instructions and troubleshooting |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development workflow, coding standards, and PR guidelines |
| [documentation/MODEL_EVALUATION_REPORT.md](documentation/MODEL_EVALUATION_REPORT.md) | Detailed ML, NLP, RAG, and anomaly benchmark report |
| [documentation/DATASET_CATALOG.md](documentation/DATASET_CATALOG.md) | Public dataset sources, licenses, and limitations |

---

## Future Enhancements
- Streaming Server-Sent Events (SSE) token output in the AI Assistant UI.
- Scheduled automated retraining pipelines with model promotion/rollback approvals.
- Live webhook/Slack/email connectors behind the existing LangGraph approval gate.
- Full Playwright end-to-end browser regression suite in GitHub Actions.
- Optional Qdrant Cloud adapter alongside the native PostgreSQL `pgvector` store.

---

## License

Please review [`LICENSE`](LICENSE) (currently MIT — update if you prefer another license).
