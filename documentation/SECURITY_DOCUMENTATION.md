# Security Documentation

## Controls Implemented
1. **Password Security**: Argon2id hashing (`argon2-cffi`, time_cost=2, memory_cost=65536, parallelism=2) with transparent rehash check and password complexity policy.
2. **Token Lifecycle**: Short-lived signed JWT access tokens (`15 min` default, HS256, `iss`, `iat`, `exp`, `jti`, `tv`). Opaque refresh tokens stored strictly as SHA-256 hashes with **family-based reuse detection**. Incrementing `users.token_version` immediately revokes active access tokens on password reset, password change, role change, deactivation, or logout-all.
3. **RBAC & Tenant Isolation**: 6 roles (`super_admin`, `org_admin`, `business_manager`, `data_analyst`, `support_manager`, `employee`) mapped to granular permissions enforced strictly via backend FastAPI dependencies. `enforce_org_isolation(...)` guards every organization-owned query and writes `access.denied` audit entries on cross-org attempts.
4. **Pre-Retrieval RAG Security**: `organization_id` and `allowed_roles` filter vector/BM25 candidates *before* similarity scoring or LLM context construction. Direct and indirect prompt-injection patterns are detected/neutralized; secrets/SSNs/API keys are redacted.
5. **Upload Validation**: Extension allowlist (`.pdf`, `.docx`, `.txt`, `.csv`, `.xlsx`), size limits, magic-byte checks, OOXML zip-bomb & macro (`vbaProject.bin`) guards, null-byte checks, and path-traversal-safe storage URIs.
6. **Agent Safety**: Explicit tool allowlist, Pydantic argument validation, RBAC verification per tool, per-tool execution timeouts, step limits, mandatory human-in-the-loop approval for consequential actions, and idempotent `409 Conflict` replay blocking.
7. **Database & API Protection**: Parameterized SQLAlchemy ORM queries (mitigating SQL injection), sliding-window rate limiting on auth endpoints (`429` + `Retry-After`), Nginx security headers, masked DB exceptions, and zero hardcoded secrets (production config rejects placeholder `SECRET_KEY`, `COOKIE_SECURE=false`, or `EXPOSE_DEV_TOKENS=true`).
8. **Telemetry Privacy**: Raw user prompts, document text, and LLM responses are excluded from Prometheus metric labels and structured access logs.

## Production Recommendations
- Terminate TLS at a reverse proxy/load balancer with `COOKIE_SECURE=true`.
- Replace local SQLite/filesystem storage with managed PostgreSQL (`pgvector`), Redis, and S3/GCS/Azure Blob storage.
- Rotate `SECRET_KEY` and external API keys via a secrets manager (AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault).
- Restrict `/metrics` scraping to the internal cluster network (do not expose publicly).
