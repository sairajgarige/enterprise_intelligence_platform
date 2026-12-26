# Security Architecture & Controls

Security is enforced on the **backend API, database query layer, retrieval pipeline, and agent runtime** — never solely via frontend UI hiding.

## 1. Authentication & Session Security
- **Password Hashing**: Argon2id via `argon2-cffi`. Plaintext passwords are never logged or returned.
- **Access Tokens**: Short-lived signed JWTs (`HS256`, configurable expiry default `15 min`, issuer claim verified). Stored strictly in memory on the frontend (never `localStorage`).
- **Refresh-Token Rotation**: Opaque SHA-256-hashed refresh tokens stored in `HttpOnly`, `SameSite`, `Secure` (production) cookies. Reusing a rotated token revokes the entire token family.
- **Global Revocation**: `users.token_version` increments on password change, reset, or logout-all, immediately invalidating existing access tokens.
- **Non-Enumerating Password Reset**: Always responds with a neutral message regardless of whether the email exists.
- **Rate Limiting**: Auth endpoints enforce sliding-window rate limits backed by Redis (with graceful in-memory fallback when Redis is unavailable).

## 2. Role-Based Access Control (8 Roles)
Permissions are declared in `backend/app/core/permissions.py` and checked via FastAPI dependencies (`require_permissions(...)`):
- `super_admin` — Full platform permission set.
- `org_admin` — Full organization scope (users, roles, invites, org settings, audit logs, docs, AI, analytics).
- `business_manager` — Sales/revenue/finance analytics, workflows, audit logs; cannot mutate users or roles.
- `hr_manager` — HR documents & workforce analytics; blocked (`403`) from sales/finance datasets and admin endpoints.
- `data_analyst` — Authorized datasets, ML models, predictions, docs, analytics; blocked from admin user management & HR reports.
- `support_manager` — Customer intelligence & support docs; blocked from finance/HR/IT restricted datasets & admin endpoints.
- `it_ops_manager` — Infrastructure telemetry, anomalies, incidents, workflows; blocked from HR/finance & admin endpoints.
- `employee` — Org-wide authorized knowledge documents & assistant only; blocked from all restricted departmental datasets and admin routes.

## 3. Multi-Tenant Data Isolation
- Every organization-owned table carries `organization_id` (indexed FK to `organizations.id`).
- `enforce_org_isolation()` rejects cross-organization object reads/writes/deletes.
- Document deduplication (`checksum_sha256`) is scoped per `organization_id` so one tenant cannot probe whether another uploaded an identical file.
- Automated tests verify Company A cannot list, read, retrieve via RAG, or delete Company B's documents or analytics.

## 4. Document, RAG & AI Agent Safety
- **Upload Guards**: Extension allowlist, size limit (`MAX_UPLOAD_SIZE_MB`), zip-bomb ratio check, macro-enabled Office rejection, and null-byte screening.
- **Storage Privacy**: `storage_uri` is never returned in API JSON responses. Local storage blocks path traversal; S3 storage validates bucket match and blocks `..` key segments.
- **Pre-Retrieval Authorization**: `document_chunks` duplicates `organization_id` and `allowed_roles`, filtering *before* vector/BM25 ranking and LLM generation.
- **Prompt-Injection Defense & Redaction**: Uploaded chunks and user queries are scanned for injection patterns; sensitive tokens (API keys, SSN-like strings) are redacted before indexing.
- **Citation Verification**: Out-of-range or invented `[Source N]` citations are automatically stripped before returning answers.
- **Agent Safety**: LangGraph workflows use an explicit tool allowlist, Pydantic argument validation, per-tool RBAC checks, execution timeouts, and mandatory HITL approval gates with `409` replay idempotency.

## 5. Production Guardrails & Secret Management
- `Settings.validate_production_security()` refuses startup when `ENVIRONMENT=production` if:
  - `SECRET_KEY` is missing or placeholder (`CHANGE_ME*`).
  - `COOKIE_SECURE` is `False` (or `COOKIE_SAMESITE="none"` without `COOKIE_SECURE=True`).
  - `EXPOSE_DEV_TOKENS` is `True`.
  - `STORAGE_BACKEND="s3"` without `S3_BUCKET`.
- `/api/v1/demo/accounts` automatically disables itself and omits `demo_password` when `ENVIRONMENT=production`.
- `.gitignore` excludes `.env`, `.env.*` (except `*.example`), `*.pem`, `*.key`, `*.db`, `storage/`, `*.joblib`, `mlruns/`, `node_modules/`, and `dist/`.

## 6. Reporting & Remediation
- Full Git history was scanned during the portfolio audit — **zero real credentials** exist in any commit.
- If a credential is ever pasted into chat, logs, or an issue, **rotate it immediately** in the provider dashboard rather than relying on deletion alone.
