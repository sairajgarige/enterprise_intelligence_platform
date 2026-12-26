# Production Cloud Deployment Runbook

Target architecture for **Enterprise Intelligence & Autonomous AI Platform**:

- **Frontend**: Vercel (React 18 + TypeScript + Vite SPA)
- **Backend**: Render (FastAPI + Docker, Blueprint in [render.yaml](../render.yaml))
- **Database + Vector Store**: Neon PostgreSQL (with `pgvector` extension enabled)
- **Redis**: Upstash Redis (rate limiting & caching; graceful fallback if omitted)
- **Object Storage**: Backblaze B2 private bucket (`eip-documents-prod`, S3-compatible API, `STORAGE_BACKEND=s3`, 10 GB free tier with no payment card)

> **Important:** Never commit `.env` files, API keys, database URLs, or private company files.

---

## 1. Neon PostgreSQL (with `pgvector`)
1. Create a new project in [Neon](https://neon.tech).
2. Open the SQL Editor and run:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Copy the pooled/direct connection string and replace `postgres://` with `postgresql+psycopg2://` (preserving `?sslmode=require`).

## 2. Backblaze B2 Private Document Storage
1. Sign in to [Backblaze B2](https://www.backblaze.com/cloud-storage) (no payment card required for the 10 GB free tier).
2. Create a **Private** bucket named `eip-documents-prod`.
3. Create a bucket-scoped **Application Key** (Read & Write access restricted to `eip-documents-prod`).
4. Extract your region directly from your bucket's S3-compatible endpoint (`https://s3.<BACKBLAZE_REGION>.backblazeb2.com`) and configure in Render:
   - `STORAGE_BACKEND=s3`
   - `S3_ENDPOINT_URL=<BACKBLAZE_S3_ENDPOINT>`
   - `S3_REGION=<BACKBLAZE_REGION>`
   - `S3_BUCKET=eip-documents-prod`
   - `S3_ACCESS_KEY_ID=<BACKBLAZE_KEY_ID>`
   - `S3_SECRET_ACCESS_KEY=<BACKBLAZE_APPLICATION_KEY>`
   - `S3_PREFIX=documents`

## 3. Upstash Redis (Recommended)
1. Create a Redis database in [Upstash](https://upstash.com).
2. Copy the TLS URI (`rediss://default:<password>@<host>:6379`) into `REDIS_URL`.

## 4. Backend on Render (Docker)
1. Push this repository to GitHub under `https://github.com/sairajgarige/<repo-name>`.
2. In Render → **New** → **Blueprint**, select your GitHub repository. Render detects [render.yaml](../render.yaml) automatically.
3. Configure the `sync: false` secrets:
   - `DATABASE_URL` (Neon URL)
   - `REDIS_URL` (Upstash URL)
   - `BACKEND_CORS_ORIGINS` (your Vercel URL, e.g. `https://eip-platform.vercel.app`)
   - `S3_ENDPOINT_URL`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` (Backblaze B2)
   - Optional: `LLM_PROVIDER=openai_compatible`, `LLM_API_BASE_URL`, `LLM_API_KEY`
4. Render builds `backend/Dockerfile` with repository-root context, runs `alembic upgrade head` automatically, and verifies `GET /health`.

## 5. Frontend on Vercel (React + Vite)
1. In Vercel → **Add New Project**, import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Vercel reads [frontend/vercel.json](../frontend/vercel.json):
   - Framework: `Vite`
   - Build Command: `npm run build`
   - Output Directory: `dist`
4. Add environment variable:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com` (no trailing slash)
   - `VITE_API_V1_PREFIX=/api/v1`
5. Deploy, then update `BACKEND_CORS_ORIGINS` on Render to match the exact Vercel domain.

## 6. Post-Deployment Verification
```bash
bash scripts/health-check.sh https://<your-render-service>.onrender.com https://<your-app>.vercel.app
```
- Confirm `/health` returns `{"status": "ok", "database": "up", "storage_backend": "s3"}`.
- Register **Company A** and **Company B** on `/register`, upload a document to each, and verify strict cross-organization isolation in `/documents`, `/assistant`, and `/api/v1/documents`.
- Refresh nested SPA routes (`/assistant`, `/documents`, `/models`, `/anomalies`) directly to verify Vercel rewrites.

## 7. Optional Nexora Demo Seed
Demo accounts are **disabled by default in production** (`DEMO_MODE_ENABLED=false`). To run an isolated recruiter staging demo, use a **separate staging environment** with `ENVIRONMENT=staging`, `DEMO_MODE_ENABLED=true`, and run:
```bash
python backend/scripts/seed_demo.py
```
