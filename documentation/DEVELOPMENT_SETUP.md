# Development Setup Guide

## Prerequisites

- **Python** 3.10+ (3.11 recommended, matches container image)
- **Node.js** 20+ and **npm**
- **Docker** & **Docker Compose v2** (recommended for running PostgreSQL + pgvector and Redis)
- **Git**

## 1. Environment Configuration

Copy the environment template and replace placeholder values:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Generate a strong secret key for `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit `.env` files to source control.

## 2. Running the Full Stack with Docker Compose

```bash
docker compose up --build
```

The backend container automatically runs `alembic upgrade head` after PostgreSQL and Redis pass their health checks.

Validate Compose configuration without starting containers:

```bash
docker compose config
```

## 3. Running Locally Without Docker

### Backend (`backend/`)

```bash
cd backend
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set `DATABASE_URL` in your shell or `.env`. If PostgreSQL is not installed locally, you can use SQLite for local foundation verification:

```powershell
$env:DATABASE_URL="sqlite:///./local_dev.db"
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API endpoints:
- Interactive docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/v1/health`
- System info: `http://localhost:8000/api/v1/system/info`

### Frontend (`frontend/`)

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server runs at `http://localhost:5173` and proxies `/api` requests to `http://localhost:8000` by default (configurable via `VITE_API_PROXY_TARGET`).

Production build & type-checking:

```bash
npm run typecheck
npm run build
```

## 4. Running Automated Tests

From the project root `enterprise-intelligence-platform/`:

```bash
pytest
```

Tests automatically use isolated temporary SQLite databases so they do not mutate development or production data.
