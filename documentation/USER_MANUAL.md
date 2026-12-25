# User Manual

1. **Onboarding**: Open `/register` to create your organization (you become `Organization Administrator`), or follow an invite link (`/register?invite=<token>`). Sign in at `/login`.
2. **Overview Dashboard (`/`)**: View real tenant KPIs, system health/latency chart, pending workflow approvals banner, sentiment/category snapshots, and active champion ML models.
3. **Knowledge Intelligence (`/documents`)**: Upload PDF, DOCX, TXT, CSV, or XLSX files. Optionally restrict access by role (`allowed_roles`) and configure chunk size/overlap. Inspect extracted chunks once status reaches `indexed`.
4. **AI Assistant (`/assistant`)**: Ask questions grounded in your authorized documents. Toggle retrieval mode (`Hybrid`, `Semantic`, `BM25`) and cross-encoder reranking. Click any `[Source N]` badge to inspect the exact document chunk in the right Citation Panel.
5. **Predictive Analytics (`/models`)**: Compare trained classification, regression, and forecasting models; run live forecasts with 95% confidence intervals; execute single-row predictions with local SHAP feature attributions; review tenant prediction history.
6. **Customer Intelligence (`/customer-intelligence`)**: Analyze incoming tickets (sentiment, 6-class category, ML-predicted priority, intent, NER, NMF topic, FLAN-T5 summary), filter tickets, and explicitly confirm business priority without mutating the model's prediction.
7. **Anomaly Detection (`/anomalies`)**: Inspect NAB AWS CloudWatch baselines and anomaly markers, compare 5 detectors, filter alerts by severity/status, add investigation notes, and acknowledge/resolve alerts.
8. **AI Agents & Workflow Approvals (`/workflows`, `/approvals`)**: Run the 5-node LangGraph workflow (e.g., *"Analyze all high-priority customer complaints and prepare a report for the support team."*), inspect tool activity traces, and approve or reject consequential actions.
9. **Root Cause Analysis & Decision Intelligence (`/rca`, `/decision`)**: Generate observational RCA reports with hypothesis tests and causal disclaimers; run the HiGHS Linear Programming staffing optimizer and compare scenarios.
10. **Model Monitoring (`/monitoring`)**: Inspect unified lineage, licenses, thresholds, and MLflow run IDs across all ML, NLP, and anomaly detection models.
11. **Administration & Profile (`/admin/users`, `/admin/organization`, `/audit-logs`, `/profile`)**: Manage team members, invitations, roles, organization profile, audit trails, and password/sessions.
