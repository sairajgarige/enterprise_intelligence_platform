# Deployment Guide

> **Deployment Status Note**: This repository is prepared for Docker Compose and cloud container deployment (AWS ECS/EKS, GCP Cloud Run/GKE, Azure Container Apps). Live cloud deployment and Docker container startup were **not** executed in the local development environment because Docker CLI is not installed locally.

## 1. Environment Configuration
Copy `.env.example` to `.env` and populate strong secrets:
- `ENVIRONMENT=production`
- `SECRET_KEY` (`python -c "import secrets; print(secrets.token_hex(32))"`)
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- `GRAFANA_ADMIN_USER`, `GRAFANA_ADMIN_PASSWORD`
- `COOKIE_SECURE=true`, `EXPOSE_DEV_TOKENS=false`
- Optional external LLM: `LLM_PROVIDER=openai_compatible`, `LLM_API_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL_NAME`

## 2. Database & Migrations
The PostgreSQL container uses `pgvector/pgvector:pg16` and executes `infrastructure/docker/postgres/init.sql` (`pgcrypto` + `vector` extensions). The backend container runs:
```bash
alembic upgrade head
```
Revisions: `20261225_0001` (foundation) → `0002` (auth/tokens/invites) → `0003` (`document_chunks` + HNSW pgvector index) → `0004` (`customer_tickets`) → `0005` (`anomaly_alerts`).

## 3. Starting the Full Stack (Docker Compose)
```bash
docker compose config -q
docker compose up --build -d
```
Services: `postgres` (5432), `redis` (6379), `backend` (8000), `frontend` (3000), `mlflow` (5000), `prometheus` (9090), `grafana` (3001).

## 4. Model & Storage Configuration
- Trained artifacts reside in `ml_engine/artifacts/` and `nlp_engine/artifacts/`. To reproduce from scratch:
  1. `python -m data_engineering.ingestion.download_datasets`
  2. `python -m data_engineering.ingestion.download_nlp_datasets`
  3. `python -m data_engineering.ingestion.download_anomaly_datasets`
  4. `python -m ml_engine.training.train_all`
  5. `python -m nlp_engine.pipelines.train_customer_nlp`
  6. `python -m ml_engine.anomaly_detection.detectors`
- Document uploads persist under `UPLOAD_STORAGE_DIR` (mount persistent volume or swap `LocalObjectStorage` for S3/MinIO in production).

## 5. Backups & Rollback
- **Database Backup**: `pg_dump -U $POSTGRES_USER -Fc $POSTGRES_DB > backup_$(date +%Y%m%d).dump`
- **Database Restore**: `pg_restore -U $POSTGRES_USER -d $POSTGRES_DB --clean backup_YYYYMMDD.dump`
- **Schema Rollback**: `alembic downgrade -1` (verify data compatibility before downgrading in production).
- **App Rollback**: Redeploy prior immutable Docker image tag (e.g., `eip-backend:<prev-sha>`, `eip-frontend:<prev-sha>`).
- **Model Rollback**: Restore previous `.joblib` artifact and `model_catalog.json` / MLflow registered version.
