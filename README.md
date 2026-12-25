# Enterprise Intelligence & Autonomous AI Platform

A complete, modular, production-oriented enterprise AI/ML platform integrating **Authentication & Multi-Tenant RBAC**, **Hybrid RAG with Pre-Retrieval Authorization**, **MLflow-Tracked Predictive Analytics & Exact TreeSHAP**, **Customer Intelligence & NLP (incl. DistilBERT SST-2)**, **Operational Anomaly Detection (5 Algorithms incl. PyTorch Autoencoder)**, **Stateful LangGraph AI Agents with Human Approval**, **Root Cause Analysis & HiGHS LP Decision Intelligence**, and **Prometheus / Grafana / Drift Monitoring**.

> **Status: All 10 Development Phases Complete** — Ready for professional AI/ML engineering demonstration.

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Set strong values for SECRET_KEY, POSTGRES_PASSWORD, and GRAFANA_ADMIN_PASSWORD
docker compose up --build -d
```

- Frontend: `http://localhost:3000`
- Backend API / Swagger Docs: `http://localhost:8000/docs`
- MLflow Tracking UI: `http://localhost:5000`
- Prometheus: `http://localhost:9090` (scraping `/metrics`)
- Grafana: `http://localhost:3001`

## Architecture & Repository Layout

```text
enterprise-intelligence-platform/
├── frontend/               # React 18 + TypeScript + Vite + Tailwind + Recharts (13 sections)
├── backend/                # FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic (5 migrations)
├── ai_engine/              # LangGraph 5-node agents, allowlisted tools, hybrid RAG, LLM adapters
├── ml_engine/              # Classification, regression, forecasting, SHAP, anomaly, RCA, LP optimizer, drift
├── nlp_engine/             # PDF/DOCX/TXT/CSV/XLSX extractors, SentenceTransformers, sentiment/category/intent/NER/NMF
├── data_engineering/       # Public dataset downloaders, SHA-256 manifests, validation, leak-free pipelines
├── infrastructure/         # PostgreSQL pgvector init, Prometheus, Grafana provisioning & dashboard, env templates
├── .github/workflows/      # GitHub Actions CI pipeline (pytest, typecheck, Vite build, Docker build)
├── tests/                  # 14 unit, integration, ML, RAG, agent, and security audit test modules
└── documentation/          # Complete technical documentation suite
```

## Documentation Index

- [System Architecture](documentation/SYSTEM_ARCHITECTURE.md)
- [Database Design](documentation/DATABASE_DESIGN.md)
- [API Documentation](documentation/API_DOCUMENTATION.md)
- [AI/ML Methodology](documentation/AI_ML_METHODOLOGY.md)
- [Dataset Catalog & Provenance](documentation/DATASET_CATALOG.md)
- [Model Evaluation Report](documentation/MODEL_EVALUATION_REPORT.md)
- [Security Documentation](documentation/SECURITY_DOCUMENTATION.md)
- [Deployment Guide](documentation/DEPLOYMENT_GUIDE.md)
- [User Manual](documentation/USER_MANUAL.md)
- [Testing Report](documentation/TESTING_REPORT.md)
- [Development Setup Guide](documentation/DEVELOPMENT_SETUP.md)

## Key Highlights
- **Zero fake AI outputs or simulated analytics**: Every model is genuinely trained/evaluated on documented public datasets (UCI Bank Marketing, UCI Garment Productivity, U.S. Census Retail Sales, NYC 311, Amazon Multi-EN, Bitext, Tobi-Bueck Support Tickets, Numenta NAB AWS CloudWatch).
- **Local neural models verified offline**: `all-MiniLM-L6-v2`, `ms-marco-TinyBERT-L-2-v2`, `google/flan-t5-base`, and `distilbert-base-uncased-finetuned-sst-2-english`.
- **Enterprise security**: Argon2id, JWT + rotating refresh tokens with reuse detection, 6-role granular RBAC, tenant-isolated SQL/RAG/agent queries, prompt-injection defense, and append-oriented audit logging.
