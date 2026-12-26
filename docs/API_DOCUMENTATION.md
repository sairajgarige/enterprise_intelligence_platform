# API Documentation

Interactive OpenAPI / Swagger UI is served at `/docs` and ReDoc at `/redoc`. OpenAPI JSON is exposed at `/api/v1/openapi.json`.

**Total verified inventory:** `64` unique paths, `70` HTTP operations.

All `/api/v1/*` endpoints (except health, system info, login, register, refresh, password reset, invitation verify, and non-production demo account catalog) require:
```http
Authorization: Bearer <access_token>
```

Error responses follow a consistent envelope:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description",
    "details": []
  }
}
```

## Root, Health & System
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | API metadata and health links |
| `GET` | `/health` | Root health check (HTTP 200 DB up / 503 down) |
| `GET` | `/metrics` | Prometheus metrics scrape endpoint |
| `GET` | `/api/v1/health` | Full dependency health check (DB + Redis latencies) |
| `GET` | `/api/v1/health/live` | Liveness probe |
| `GET` | `/api/v1/health/ready` | Readiness probe |
| `GET` | `/api/v1/system/info` | Non-secret platform version and environment metadata |

## Authentication (`/api/v1/auth`)
| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Register user (creates new org or accepts invitation) |
| `POST` | `/api/v1/auth/login` | Authenticate with email + password (issues JWT + HttpOnly refresh cookie) |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token (reuse detection revokes token family) |
| `POST` | `/api/v1/auth/logout` | Revoke active refresh token (or all sessions) and clear cookie |
| `POST` | `/api/v1/auth/password-reset/request` | Non-enumerating password reset initiation |
| `POST` | `/api/v1/auth/password-reset/confirm` | Complete reset with single-use token |
| `GET` | `/api/v1/auth/me` | Current user profile, org summary, and resolved RBAC permissions |
| `PATCH` | `/api/v1/auth/me` | Update profile name or password (increments `token_version`) |

## Organizations, Users & Audit Logs
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/organizations` | List accessible organizations |
| `POST` | `/api/v1/organizations` | Create organization (`org:create`) |
| `GET` | `/api/v1/organizations/{org_id}` | Get organization profile (`org:read`) |
| `PATCH` | `/api/v1/organizations/{org_id}` | Update organization profile (`org:update`) |
| `GET` | `/api/v1/organizations/invitations/verify` | Verify invitation token before registration |
| `GET` | `/api/v1/organizations/{org_id}/invitations` | List tenant invitations (`users:invite`) |
| `POST` | `/api/v1/organizations/{org_id}/invitations` | Create invitation (`users:invite`) |
| `DELETE` | `/api/v1/organizations/{org_id}/invitations/{invitation_id}` | Revoke pending invitation (`users:invite`) |
| `GET` | `/api/v1/users` | List organization members (`users:read`) |
| `GET` | `/api/v1/users/{user_id}` | Get member record (`users:read`) |
| `PATCH` | `/api/v1/users/{user_id}` | Update member active status / profile (`users:update`) |
| `PATCH` | `/api/v1/users/{user_id}/role` | Assign RBAC role (`users:assign_role`) |
| `GET` | `/api/v1/audit-logs` | Paginated tenant-scoped audit trail (`audit:read`) |

## Documents & Hybrid RAG
| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/api/v1/documents/upload` | Upload PDF/DOCX/TXT/CSV/XLSX & queue background indexing (`documents:write`) |
| `GET` | `/api/v1/documents` | List authorized documents (`documents:read`) |
| `GET` | `/api/v1/documents/{document_id}` | Get document metadata & status (`documents:read`) |
| `DELETE` | `/api/v1/documents/{document_id}` | Delete document, chunks, and stored object (`documents:write`) |
| `GET` | `/api/v1/documents/{document_id}/chunks` | Inspect extracted chunks & embedding state (`documents:read`) |
| `POST` | `/api/v1/rag/search` | Hybrid semantic + BM25 search with optional reranking (`documents:read`) |
| `POST` | `/api/v1/rag/query` | Grounded RAG QA with verified inline citations (`conversations:write`) |
| `GET` | `/api/v1/rag/conversations` | List caller's conversations (`conversations:read`) |
| `GET` | `/api/v1/rag/conversations/{conversation_id}/messages` | Get messages & citations (`conversations:read`) |
| `DELETE` | `/api/v1/rag/conversations/{conversation_id}` | Delete conversation (`conversations:write`) |
| `POST` | `/api/v1/rag/evaluate` | Run RAG ground-truth evaluation benchmark (`models:read`) |

## Predictive Analytics & MLflow (`/api/v1/ml`)
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/ml/models` | Model catalog, comparisons, feature importance, MLflow IDs |
| `POST` | `/api/v1/ml/predict/classification` | Run classification inference with exact SHAP attributions |
| `POST` | `/api/v1/ml/predict/regression` | Run regression inference with exact SHAP attributions |
| `POST` | `/api/v1/ml/forecast` | Generate time-series forecast with backtest & 95% CI |
| `GET` | `/api/v1/ml/predictions` | Organization-scoped prediction history |

## Customer Intelligence & NLP (`/api/v1/nlp`)
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/nlp/models` | NLP model benchmarks (LR, NB, DistilBERT SST-2, intent, priority) |
| `GET` | `/api/v1/nlp/analytics` | Sentiment, category, priority distributions & trends |
| `GET` | `/api/v1/nlp/tickets` | Filterable list of analyzed tickets |
| `POST` | `/api/v1/nlp/tickets/analyze` | Run full NLP pipeline (sentiment/category/priority/intent/NER/topic/summary) |
| `PATCH` | `/api/v1/nlp/tickets/{ticket_id}/confirm-priority` | Confirm business priority without overwriting ML prediction |
| `POST` | `/api/v1/nlp/sentiment` | Standalone sentiment prediction |
| `POST` | `/api/v1/nlp/classify` | Standalone ticket category classification |
| `POST` | `/api/v1/nlp/summarize` | Ticket summarization |

## Anomaly Detection (`/api/v1/anomalies`)
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/anomalies/models` | NAB benchmark catalog & 5-algorithm metrics |
| `GET` | `/api/v1/anomalies/benchmark/{dataset_key}` | Scored benchmark series with baseline & anomaly flags |
| `POST` | `/api/v1/anomalies/detect` | Score an uploaded metric series and create tracked alerts |
| `GET` | `/api/v1/anomalies/alerts` | Filterable org alerts (`severity`, `status`) |
| `PATCH` | `/api/v1/anomalies/alerts/{alert_id}` | Update status and append investigation notes |

## AI Agents, Workflows & Decision Intelligence
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/agents/tools` | Registered allowlisted tools & permission requirements |
| `POST` | `/api/v1/agents/run` | Execute 5-node LangGraph workflow (`workflows:execute`) |
| `GET` | `/api/v1/agents/workflows` | List execution history (`workflows:read`) |
| `GET` | `/api/v1/agents/workflows/{workflow_id}` | Inspect execution trace & generated report |
| `POST` | `/api/v1/agents/workflows/{workflow_id}/approval` | Approve or reject paused HITL action (idempotent) |
| `GET` | `/api/v1/decision/kpis` | Live org KPI aggregate counts |
| `POST` | `/api/v1/decision/rca` | Statistical root-cause investigation report |
| `POST` | `/api/v1/decision/staffing-optimize` | HiGHS Linear Programming staffing optimizer |

## Monitoring & Demo Company
| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/monitoring/summary` | Runtime telemetry & model health summary |
| `GET` | `/api/v1/monitoring/drift` | PSI / KS drift report |
| `GET` | `/api/v1/demo/accounts` | Demo role list (disabled when `ENVIRONMENT=production`) |
| `GET` | `/api/v1/demo/overview` | Role-scoped Nexora demo analytics (demo org only) |
| `GET` | `/api/v1/demo/datasets/{dataset_name}` | RBAC-gated demo dataset fetch (returns `403` for unauthorized roles) |
| `GET` | `/api/v1/demo/stats` | Demo seed statistics (Company Admin only) |
