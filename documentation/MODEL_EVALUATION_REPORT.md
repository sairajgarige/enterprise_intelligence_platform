# Model Evaluation Report

All metrics below were measured on real, documented, SHA-256 versioned public datasets during training and automated evaluation (no simulated or synthetic performance values).

## 1. RAG Evaluation (`data_engineering/datasets/rag_eval_dataset.json`, K=3, Hybrid + Cross-Encoder + FLAN-T5)
| Recall@3 | Precision@3 | MRR | Answer Relevance (cosine) | Faithfulness | Citation Correctness | Avg Latency (CPU) |
|----------|-------------|-----|---------------------------|--------------|----------------------|-------------------|
| `1.000` | `0.333` (1 rel/query ÷ 3) | `1.000` | `0.292` | `0.751` | `1.000` | `1674.5 ms` |

## 2. Predictive Analytics (`ml_engine/artifacts/model_catalog.json`)
| Task | Champion | Key Test Metrics | Runner-up / Baseline |
|------|----------|------------------|----------------------|
| **Business Classification** (UCI #222, no `duration`) | **XGBoost** | Acc `0.8122`, P `0.3059`, R `0.5000`, F1 `0.3796`, **ROC-AUC `0.7610`**, PR-AUC `0.3307` | RF ROC-AUC `0.7409`, LR `0.7350`, DT `0.6954` |
| **Project Delay Risk** (UCI #597, chrono split) | **Random Forest** | Acc `0.7917`, P `0.5893`, R `0.5500`, F1 `0.5690`, **ROC-AUC `0.7819`**, PR-AUC `0.6162` | LR ROC-AUC `0.7779`, DT `0.7674`, XGB `0.7467` |
| **Productivity Regression** (UCI #597, chrono split) | **Random Forest Reg.** | MAE `0.0814`, **RMSE `0.1197`**, R² `0.4160` | GBR RMSE `0.1258`, LR RMSE `6.6570` (collinear outlier) |
| **Sales Forecasting** (U.S. Census, 12-mo holdout) | **Exponential Smoothing** | MAE `4980.47`, **RMSE `6797.81`**, MAPE **`1.10%`** | Seasonal Naive `2.67%`, ARIMA(2,1,2) `5.63%` |
| **Support Workload Forecast** (NYC 311, 28-d holdout) | **Exponential Smoothing** | MAE `1374.27`, **RMSE `1637.64`**, MAPE **`14.31%`** | ARIMA(7,1,1) `15.25%`, Seasonal Naive `16.40%` |

## 3. Customer Intelligence & NLP (`nlp_engine/artifacts/nlp_catalog.json`)
| Task | Model | Accuracy | Macro F1 | Notes |
|------|-------|----------|----------|-------|
| Sentiment (Binary pos/neg) | **Multinomial NB** | **`0.8512`** | **`0.8512`** | Amazon Multi-EN |
| Sentiment (Binary pos/neg) | **DistilBERT SST-2** | `0.8500` | `0.8497` | Zero-shot, 300 held-out reviews |
| Sentiment (Binary pos/neg) | Logistic Regression | `0.8387` | `0.8387` | |
| Sentiment (3-class) | **Logistic Regression** | `0.6450` | **`0.6043`** | Production model (includes neutral) |
| Ticket Category (6-class) | **Logistic Regression** | `0.5996` | **`0.6020`** | Support Tickets + Bitext ACCOUNT |
| Ticket Priority (3-class) | **Multimodal LogReg** | `0.5769` | `0.5634` | Text + structured ticket metadata |
| Intent Detection (27-class) | **Logistic Regression** | `0.9939` | `0.9939` | Bitext 27-intent benchmark |

## 4. Anomaly Detection (`ml_engine/artifacts/anomaly_catalog.json` — NAB AWS CloudWatch)
| Series | Champion (Point-wise F1) | Precision | Recall | F1 | FPR | Windows | Avg Delay |
|--------|--------------------------|-----------|--------|----|-----|---------|-----------|
| `nab_ec2_cpu` | **Isolation Forest** | `0.1046` | `0.4204` | `0.1676` | `0.3983` | 2/2 | `0.0 min` |
| `nab_rds_cpu` | **Local Outlier Factor** | `0.1133` | `0.4726` | `0.1828` | `0.4096` | 2/2 | `252.5 min` |

*Low-FPR comparison (`nab_ec2_cpu`):* PyTorch Autoencoder achieved `FPR=0.0074` (2/2 windows, delay `500 min`); LOF achieved `FPR=0.0154`. Wide multi-hour NAB windows depress point-wise F1; production alerts should calibrate thresholds to an organization-specific FPR budget.
