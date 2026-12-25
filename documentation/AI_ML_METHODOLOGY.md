# AI/ML Methodology

## 1. Enterprise RAG Pipeline (`nlp_engine/`, `ai_engine/rag/`)
- **Ingestion**: Multi-format extraction (PDF, DOCX, TXT, CSV, XLSX) with magic-byte validation, OOXML zip-bomb/macro guards, NFKC cleaning, and boundary-aware overlapping chunking.
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (384-dim normalized cosine-ready vectors).
- **Pre-Retrieval Authorization**: `organization_id` and `allowed_roles` are duplicated onto `document_chunks` so access control runs *before* semantic similarity, BM25, or reranking.
- **Hybrid Retrieval**: Combines vectorized cosine similarity (`pgvector` HNSW cosine index on PostgreSQL, NumPy cosine on SQLite) with `BM25Okapi` via reciprocal rank fusion + weighted blending, followed by second-stage `cross-encoder/ms-marco-TinyBERT-L-2-v2` reranking.
- **Grounded Generation**: Supports local open-weight `google/flan-t5-base`, any `openai_compatible` HTTP endpoint (vLLM/Ollama/OpenAI/Azure), and explicit `extractive` mode. Invalid `[Source N]` references are stripped automatically.

## 2. Predictive Analytics (`ml_engine/training/`)
- **Leakage Prevention**: Train/test splits precede fitting all imputers, scalers, and encoders inside scikit-learn `Pipeline`/`ColumnTransformer`. Post-outcome leaky columns (`duration` in Bank Marketing; `actual_productivity` when predicting target miss) are excluded. Chronological splits are used for `garment_productivity` and all forecasting series.
- **Explainability**: Exact TreeSHAP via XGBoost native C++ `pred_contribs=True` (working around the SHAP 0.49 / XGBoost 3.2 `base_score` parsing quirk) and `shap.TreeExplainer` for Random Forest / Gradient Boosting.
- **MLflow Governance**: All runs, parameters, dataset version hashes, metrics, and joblib artifacts are logged to the MLflow SQLite tracking store (`ml_engine/mlruns/mlflow.db`).

## 3. Customer Intelligence & NLP (`nlp_engine/pipelines/`)
- Compares classical baselines (`TF-IDF + Logistic Regression`, `Multinomial/Complement NB`) with zero-shot **`DistilBERT SST-2`** on Amazon Multi-EN reviews.
- Separates **ML-predicted priority** from **human-confirmed business priority**.
- Includes deterministic regex NER, 6-topic unsupervised NMF modeling, `FLAN-T5` ticket summarization, and recent-vs-baseline emerging complaint growth detection.

## 4. Anomaly Detection (`ml_engine/anomaly_detection/`)
- Strictly causal shifted rolling baselines prevent spikes from masking themselves.
- Benchmarks 5 detectors: Rolling Z-Score, Isolation Forest, Local Outlier Factor (novelty mode), One-Class SVM, and a PyTorch 1D dense Autoencoder.
- Explicitly frames anomalies as **unusual operational patterns, not confirmed fraud or attacks**.

## 5. Root Cause Analysis & Decision Intelligence (`ml_engine/decision_intelligence/`)
- Runs Pearson/Spearman correlations, Welch's t-tests, Mann-Whitney U tests, and trend deltas while strictly distinguishing correlation, prediction, feature importance, and causal evidence.
- Formulates support staffing allocation as a Linear Program solved via **`scipy.optimize.linprog` (HiGHS)** grounded in Phase 4's out-of-sample Exponential Smoothing workload forecast.

## 6. Drift Monitoring (`ml_engine/evaluation/drift.py`)
- Monitors Population Stability Index (`PSI < 0.10` stable, `0.10–0.25` moderate, `>= 0.25` significant drift) paired with two-sample Kolmogorov-Smirnov (`ks_2samp`) tests.
