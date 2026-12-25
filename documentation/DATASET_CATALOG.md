# Dataset Catalog & Provenance

All predictive models in the **Enterprise Intelligence & Autonomous AI Platform** are trained exclusively on documented, openly licensed public datasets. No confidential corporate data or synthetic random business metrics are used.

| Dataset Key | Domain | Source | License | Frequency / Size | Known Limitations |
|-------------|--------|--------|---------|------------------|-------------------|
| `bank_marketing` | Business Classification (term-deposit conversion) | [UCI ML Repository #222](https://archive.ics.uci.edu/dataset/222/bank+marketing) | CC BY 4.0 | 4,521 rows (`bank.csv`) | Portuguese banking campaign (2008–2010). `duration` column is **excluded** to prevent target leakage because call duration is unknown prior to dialing. |
| `garment_productivity` | Project Delay Classification & Productivity Regression | [UCI ML Repository #597](https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees) | CC BY 4.0 | 1,197 rows | Manufacturing team delivery records (2015). Used as an open proxy for operational team productivity regression (`actual_productivity`) and delay/target-miss classification (`actual_productivity < targeted_productivity`). |
| `us_retail_sales` | Sales Forecasting | [U.S. Census Bureau Retail Sales (via Prophet open examples)](https://github.com/facebook/prophet/blob/main/examples/example_retail_sales.csv) | Public Domain (U.S. Govt Census Series; MIT repo packaging) | Monthly, 293 rows (1992–2016) | Macro-level U.S. retail sales (millions USD). Reflects macroeconomic recessions/shocks rather than individual company or SKU-level sales. |
| `nyc_311_workload` | Customer Support Workload Forecasting | [NYC Open Data — 311 Service Requests](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9) | Public Domain | Daily, 731 rows (2023–2024) | Municipal service-desk request counts used as a public proxy for support-ticket volume seasonality. Contains no private ticket content or SLA priority labels. |

## Reproducing Dataset Ingestion

```bash
python -m data_engineering.ingestion.download_datasets
```

Each dataset is saved under `data_engineering/datasets/raw/` with an immutable SHA-256 provenance manifest written to `data_engineering/datasets/manifests/<key>.json` (tracking source URL, license, version hash, row/column counts, missing values, and download timestamp).

## Leakage Prevention Policy
- **Classification & Regression**: Train/test splits happen *before* fitting imputers, scalers, and one-hot encoders inside scikit-learn `Pipeline` / `ColumnTransformer`. Leaky post-outcome columns (e.g., `duration` in `bank_marketing`, `actual_productivity` when predicting `target_missed` in `garment_productivity`) are explicitly excluded.
- **Forecasting**: Strict chronological holdout splits (`train = series[:-horizon]`, `test = series[-horizon:]`) with zero random shuffling.
