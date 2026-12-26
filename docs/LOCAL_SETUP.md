# Local Development Setup

You can run the complete platform locally either with **Docker Compose** (all 7 services incl. PostgreSQL + `pgvector`, Redis, MLflow, Prometheus, Grafana) or **directly on your machine** using SQLite (no Docker required).

## Prerequisites
- **Python 3.10+** (recommended: Python 3.11)
- **Node.js 20+** and `npm`
- **Optional:** Docker Desktop (for full Compose stack with PostgreSQL `pgvector` + Redis + Prometheus + Grafana)

---

## Option A — Full Stack via Docker Compose

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Generate strong secrets and populate .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
# Set SECRET_KEY, POSTGRES_PASSWORD, and GRAFANA_ADMIN_PASSWORD in .env

# 3. Build and start all 7 services
docker compose up --build -d

# 4. Verify health
bash scripts/health-check.sh http://localhost:8000 http://localhost:3000
```

| Service | Local URL |
| --- | --- |
| Frontend Web App | `http://localhost:3000` |
| Backend API & Swagger Docs | `http://localhost:8000/docs` |
| Root Health Check | `http://localhost:8000/health` |
| MLflow Tracking UI | `http://localhost:5000` |
| Prometheus | `http://localhost:9090` |
| Grafana | `http://localhost:3001` |

---

## Option B — Local Dev Without Docker (SQLite)

### 1. Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set local environment variables and migrate the database:

**macOS / Linux:**
```bash
export DATABASE_URL="sqlite:///./local_dev.db"
export ENVIRONMENT="development"
export EXPOSE_DEV_TOKENS="true"
export BACKEND_CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
alembic upgrade head
```

**Windows PowerShell:**
```powershell
$env:DATABASE_URL="sqlite:///./local_dev.db"
$env:ENVIRONMENT="development"
$env:EXPOSE_DEV_TOKENS="true"
$env:BACKEND_CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
.\.venv\Scripts\alembic.exe upgrade head
```

*(Optional)* Seed the fictional **Nexora Technologies Pvt. Ltd.** demo company (7 accounts, 19 PDF/XLSX/CSV documents with embeddings, 80 tickets, 6 CPU anomaly alerts):
```bash
python scripts/seed_demo.py
```

Start FastAPI:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend Setup (New Terminal)
```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **`http://127.0.0.1:5173`**. Vite automatically proxies `/api` requests to `http://127.0.0.1:8000` (override with `VITE_API_PROXY_TARGET`).

---

## Running Automated Tests
```bash
# Backend full suite
cd backend
PYTHONPATH=.. pytest ../tests/ -v

# Frontend typecheck & production build
cd frontend
npm run typecheck
npm run build
```

## Troubleshooting
- **Redis shows `down` on `/api/v1/health`**: Expected when running locally without Redis. Overall status reports `"degraded"`, database stays `"up"`, and rate limiting automatically uses an in-memory fallback.
- **First Hugging Face model load is slow**: `all-MiniLM-L6-v2`, `ms-marco-TinyBERT-L-2-v2`, `google/flan-t5-base`, and `distilbert` download once into your HF cache. Set `HF_LOCAL_FILES_ONLY=true` for offline runs once cached.
- **Windows `alembic` / `pytest` import errors**: Ensure `PYTHONPATH=..` when running `pytest` from `backend/`.
