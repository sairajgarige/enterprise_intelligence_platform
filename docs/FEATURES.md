# Platform Features & Modules

All features listed below are implemented with real backend APIs, persistent database schemas, and verified automated tests.

## 1. Enterprise Authentication & Organization Management
- User registration (creates a new tenant organization with `org_admin` role, or accepts a role-bound invitation token).
- Secure login with **Argon2id** password hashing and timing-safe checks.
- Short-lived JWT access tokens + opaque SHA-256 **refresh-token rotation** with family reuse detection.
- Immediate global session revocation via `token_version` on password changes or logout-all.
- Non-enumerating single-use password reset workflow.
- Organization profiles, user directory, invitations, role assignment, and member activation/deactivation.

## 2. Granular Role-Based Access Control (8 Roles)
| Role | Key | Primary Scope |
| --- | --- | --- |
| Super Administrator | `super_admin` | Platform-wide governance & cross-org administration |
| Organization Administrator | `org_admin` | Full tenant management, users, docs, AI, analytics, audit logs |
| Business Manager | `business_manager` | Revenue, sales, budgets, forecasts, workflows, audit logs |
| HR Manager | `hr_manager` | HR documents, workforce analytics, conversations |
| Data Analyst | `data_analyst` | Authorized datasets, ML models, predictions, analytics, docs |
| Customer Support Manager | `support_manager` | Support tickets, sentiment, complaints, conversations |
| IT Operations Manager | `it_ops_manager` | Server telemetry, anomaly alerts, incidents, workflows |
| Employee | `employee` | Org-wide authorized knowledge assistant & documents |

## 3. Knowledge Intelligence & Hybrid RAG
- Supported formats: **PDF, DOCX, TXT, CSV, XLSX**.
- Security guards: file-size caps, extension/content validation, zip-bomb & macro checks, SHA-256 per-org deduplication, prompt-injection scanning, and secret redaction before indexing.
- Background extraction, configurable chunk size/overlap, and `all-MiniLM-L6-v2` (384-dim) embeddings stored in `pgvector` (PostgreSQL) or JSON (SQLite).
- Hybrid retrieval fusing semantic cosine similarity + BM25 via Reciprocal Rank Fusion (RRF), plus `ms-marco-TinyBERT-L-2-v2` cross-encoder reranking.
- Configurable LLM adapters: `local_hf` (`google/flan-t5-base`), `openai_compatible` (vLLM / Ollama / OpenAI-compatible APIs), and `extractive` (zero-hallucination snippet synthesis).
- Verifiable inline source citations (hallucinated citation numbers are stripped automatically) and uncertainty handling when retrieval confidence is low.
- Built-in RAG evaluation endpoint (`Recall@K`, `Precision@K`, `MRR`, relevance, faithfulness, citation accuracy, latency).

## 4. Predictive Analytics & ML Engine
- Leak-free data pipelines with SHA-256 versioned public datasets and time-aware splits for forecasting.
- **Classification**: Logistic Regression, Decision Tree, Random Forest, XGBoost (`Accuracy`, `Precision`, `Recall`, `F1`, `ROC-AUC`, `PR-AUC`).
- **Regression**: Linear Regression, Random Forest Regressor, Gradient Boosting (`MAE`, `RMSE`, `R²`).
- **Forecasting**: Seasonal Naive, Exponential Smoothing, ARIMA with 95% confidence intervals.
- **Explainability**: Global feature importance + exact local **TreeSHAP** attributions.
- **MLflow Tracking**: Dataset versions, parameters, metrics, artifacts, and run lineage.

## 5. Customer Intelligence & NLP Engine
- Sentiment analysis (comparing Logistic Regression, Naive Bayes, and zero-shot **DistilBERT SST-2**).
- 6-class support ticket categorization (`Technical Issues`, `Payment Problems`, `Account Issues`, `Product Complaints`, `Delivery Problems`, `General Inquiries`).
- Multimodal ticket priority prediction explicitly separated from human-confirmed business priority (`predicted_priority` vs `confirmed_priority`).
- 27-class intent detection, deterministic Named Entity Recognition (NER), 6-topic NMF modeling, FLAN-T5 summarization, and emerging complaint trends.

## 6. Anomaly Detection Engine
- Benchmarked on real **Numenta Anomaly Benchmark (NAB)** AWS CloudWatch time series.
- Compares 5 detectors: Rolling Z-Score, Isolation Forest, Local Outlier Factor, One-Class SVM, and PyTorch 1D Autoencoder.
- Structured alert records (score, severity, observed value, baseline range, supporting evidence) with lifecycle tracking (`open` → `acknowledged` → `investigating` → `resolved` / `false_positive`) and investigation notes.
- Explicit interpretation notice clarifying anomalies represent unusual statistical patterns, not confirmed fraud or attacks.

## 7. AI Agents & Autonomous Workflows
- Stateful 5-node **LangGraph** orchestrator (`request_understanding` → `knowledge_retrieval` → `data_analysis` → `reporting` → `workflow_execution`).
- Allowlisted enterprise tools with Pydantic schemas, timeouts, RBAC permission verification, and execution audit traces.
- Mandatory **Human-in-the-Loop (HITL)** approval gates with `409 Conflict` replay idempotency for consequential actions (outbound emails, mutations, exports).

## 8. Root Cause Analysis & Decision Intelligence
- Statistical investigation combining Pearson/Spearman correlations, Welch t-tests, Mann-Whitney U tests, trend comparison, and SHAP drivers.
- Explicit 4-tier evidence hierarchy separating **correlation**, **prediction**, **feature importance**, and **causal evidence**.
- Forecast-driven **HiGHS Linear Programming** staffing optimizer (`scipy.optimize.linprog`) comparing alternative scenarios under budget and SLA constraints.

## 9. MLOps, Monitoring & Governance
- Prometheus metrics endpoint (`/metrics`) tracking HTTP volume/latency, ML predictions, LLM requests, and loaded models.
- Drift detection endpoint (`/api/v1/monitoring/drift`) computing PSI and KS statistics.
- Grafana provisioning and prebuilt 5-panel operational dashboard.
- Append-oriented tenant-scoped audit logs across auth, RBAC, documents, ML, and agent actions.

## 10. Preconfigured Demo Company (Optional, Non-Production)
- **Nexora Technologies Pvt. Ltd.** (`DEMO DATA`, fictional Hyderabad IT company, 50 employees, 5 departments).
- 7 role-specific demo accounts with real Argon2id authentication and live role switching.
- 19 generated PDF/XLSX/CSV documents (382 embedded chunks), 80 support tickets, 6 CPU anomaly alerts, and tailored role dashboards.
- Automatically disabled when `ENVIRONMENT=production`.
