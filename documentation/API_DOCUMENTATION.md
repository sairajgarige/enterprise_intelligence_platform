# API Documentation

Interactive OpenAPI documentation is served live at `GET /docs` (Swagger UI), `GET /redoc`, and `GET /api/v1/openapi.json`.

## Endpoint Groups

| Group | Prefix | Key Endpoints |
|-------|--------|---------------|
| Health & System | `/api/v1` | `GET /health`, `GET /health/live`, `GET /health/ready`, `GET /system/info` |
| Monitoring | `/` & `/api/v1/monitoring` | `GET /metrics` (Prometheus), `GET /api/v1/monitoring/summary`, `GET /api/v1/monitoring/drift` |
| Auth | `/api/v1/auth` | `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `POST /password-reset/request`, `POST /password-reset/confirm`, `GET/PATCH /me` |
| Organizations | `/api/v1/organizations` | `GET/POST /`, `GET/PATCH /{org_id}`, `GET/POST/DELETE /{org_id}/invitations`, `GET /invitations/verify` |
| Users | `/api/v1/users` | `GET /`, `GET/PATCH /{user_id}`, `PATCH /{user_id}/role` |
| Audit Logs | `/api/v1/audit-logs` | `GET /` (paginated, filterable by `action`, `outcome`) |
| Documents | `/api/v1/documents` | `POST /upload`, `GET /`, `GET /{id}`, `GET /{id}/chunks`, `DELETE /{id}` |
| RAG | `/api/v1/rag` | `POST /search`, `POST /query`, `GET /conversations`, `GET /conversations/{id}/messages`, `DELETE /conversations/{id}`, `POST /evaluate` |
| Predictive ML | `/api/v1/ml` | `GET /models`, `POST /predict/classification`, `POST /predict/regression`, `POST /forecast`, `GET /predictions` |
| Customer NLP | `/api/v1/nlp` | `GET /models`, `POST /sentiment`, `POST /classify`, `POST /summarize`, `POST /tickets/analyze`, `GET /tickets`, `PATCH /tickets/{id}/confirm-priority`, `GET /analytics` |
| Anomaly & Alerts | `/api/v1/anomalies` | `GET /models`, `GET /benchmark/{dataset_key}`, `POST /detect`, `GET /alerts`, `PATCH /alerts/{id}` |
| AI Agents | `/api/v1/agents` | `GET /tools`, `POST /run`, `GET /workflows`, `GET /workflows/{id}`, `POST /workflows/{id}/approval` |
| Decision & RCA | `/api/v1/decision` | `GET /kpis`, `POST /rca`, `POST /staffing-optimize` |

All protected routes require `Authorization: Bearer <access_token>` and enforce granular RBAC permissions plus organization isolation on the backend. Errors return a uniform envelope: `{"error": {"code", "message", "details", "request_id", "timestamp"}}`.
