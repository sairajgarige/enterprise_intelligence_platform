"""Reproducible ML training, model comparison, SHAP analysis, and MLflow tracking.

Trains genuine models on documented public datasets in `data_engineering/datasets/raw/`:
1. Business Classification (UCI Bank Marketing #222)
2. Project Delay / Target-Miss Classification (UCI Garment Productivity #597)
3. Team Productivity Regression (UCI Garment Productivity #597)
4. Sales Forecasting (U.S. Census Advance Retail Sales, FRED RSXFS)
5. Customer Support Workload Forecasting (NYC 311 Daily Service Requests)
"""

from __future__ import annotations

import json
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from xgboost import XGBClassifier

from data_engineering.ingestion.download_datasets import MANIFEST_DIR, RAW_DIR
from data_engineering.pipelines.preprocessing import (
    build_tabular_preprocessor,
    engineer_garment_features,
    prepare_time_series,
)
from data_engineering.validation.validator import (
    summarize_quality_report,
    validate_dataframe,
)
from ml_engine.evaluation.metrics import (
    compute_classification_metrics,
    compute_forecast_metrics,
    compute_regression_metrics,
)
from ml_engine.explainability.explainer import extract_global_feature_importance

warnings.filterwarnings("ignore")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
MLRUNS_DIR = PROJECT_ROOT / "mlruns"
CATALOG_PATH = ARTIFACTS_DIR / "model_catalog.json"
RANDOM_SEED = 42


def _load_manifest(key: str) -> dict[str, Any]:
    path = MANIFEST_DIR / f"{key}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _configure_mlflow(experiment_name: str) -> str:
    MLRUNS_DIR.mkdir(parents=True, exist_ok=True)
    db_path = (MLRUNS_DIR / "mlflow.db").resolve()
    tracking_uri = f"sqlite:///{db_path.as_posix()}"
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)
    return tracking_uri


def train_bank_marketing_classification() -> dict[str, Any]:
    """Train & compare 4 classifiers on UCI Bank Marketing (excluding leaky 'duration')."""
    manifest = _load_manifest("bank_marketing")
    df = pd.read_csv(RAW_DIR / manifest["local_filename"], sep=manifest["sep"])
    quality = validate_dataframe(df, required_columns=["y", "age", "job", "balance"], target_column="y")

    # Explicitly exclude 'duration' to prevent target leakage!
    numeric_features = ["age", "balance", "day", "campaign", "pdays", "previous"]
    categorical_features = ["job", "marital", "education", "default", "housing", "loan", "contact", "month", "poutcome"]
    feature_cols = numeric_features + categorical_features

    X = df[feature_cols].copy()
    y = (df["y"].astype(str).str.strip().str.lower() == "yes").astype(int).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    pos_weight = float((y_train == 0).sum() / max(1, (y_train == 1).sum()))
    candidates = {
        "logistic_regression": (
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED),
            True,
        ),
        "decision_tree": (
            DecisionTreeClassifier(max_depth=6, class_weight="balanced", random_state=RANDOM_SEED),
            False,
        ),
        "random_forest": (
            RandomForestClassifier(
                n_estimators=200,
                max_depth=12,
                class_weight="balanced_subsample",
                random_state=RANDOM_SEED,
                n_jobs=-1,
            ),
            False,
        ),
        "xgboost": (
            XGBClassifier(
                n_estimators=180,
                max_depth=4,
                learning_rate=0.07,
                subsample=0.85,
                colsample_bytree=0.85,
                scale_pos_weight=pos_weight,
                eval_metric="logloss",
                random_state=RANDOM_SEED,
                n_jobs=-1,
            ),
            False,
        ),
    }

    return _run_classification_suite(
        task_key="business_classification",
        display_name="Term Deposit Conversion Classifier",
        dataset_manifest=manifest,
        quality_summary=summarize_quality_report(quality),
        candidates=candidates,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
        X_train=X_train,
        X_test=X_test,
        y_train=y_train,
        y_test=y_test,
        selection_metric="roc_auc",
        positive_label="subscribed",
        negative_label="not_subscribed",
        sample_input=X_test.iloc[0].to_dict(),
    )


def train_project_delay_classification() -> dict[str, Any]:
    """Train & compare 4 classifiers predicting delivery target-miss / delay risk."""
    manifest = _load_manifest("garment_productivity")
    raw_df = pd.read_csv(RAW_DIR / manifest["local_filename"])
    df = engineer_garment_features(raw_df)
    quality = validate_dataframe(
        df,
        required_columns=["targeted_productivity", "actual_productivity", "department", "no_of_workers"],
        target_column="actual_productivity",
    )

    # Target: 1 = delayed / missed productivity target, 0 = met or exceeded target.
    y = (df["actual_productivity"] < df["targeted_productivity"]).astype(int).to_numpy()
    numeric_features = [
        "team", "targeted_productivity", "smv", "wip", "over_time", "incentive",
        "idle_time", "idle_men", "no_of_style_change", "no_of_workers",
        "month", "day_of_month", "overtime_per_worker", "wip_per_worker", "incentive_per_worker",
    ]
    categorical_features = ["quarter", "department", "day"]
    X = df[numeric_features + categorical_features].copy()

    # Chronological split by date (prevents leaking future operational conditions).
    order = pd.to_datetime(df["date"], errors="coerce").argsort().to_numpy()
    split_idx = int(len(order) * 0.8)
    train_idx, test_idx = order[:split_idx], order[split_idx:]
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    candidates = {
        "logistic_regression": (
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED),
            True,
        ),
        "decision_tree": (
            DecisionTreeClassifier(max_depth=5, class_weight="balanced", random_state=RANDOM_SEED),
            False,
        ),
        "random_forest": (
            RandomForestClassifier(
                n_estimators=200,
                max_depth=10,
                class_weight="balanced",
                random_state=RANDOM_SEED,
                n_jobs=-1,
            ),
            False,
        ),
        "xgboost": (
            XGBClassifier(
                n_estimators=160,
                max_depth=4,
                learning_rate=0.06,
                subsample=0.85,
                colsample_bytree=0.85,
                eval_metric="logloss",
                random_state=RANDOM_SEED,
                n_jobs=-1,
            ),
            False,
        ),
    }

    return _run_classification_suite(
        task_key="project_delay_prediction",
        display_name="Project Delivery Delay Risk Classifier",
        dataset_manifest=manifest,
        quality_summary=summarize_quality_report(quality),
        candidates=candidates,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
        X_train=X_train,
        X_test=X_test,
        y_train=y_train,
        y_test=y_test,
        selection_metric="roc_auc",
        positive_label="delayed_or_below_target",
        negative_label="on_target",
        sample_input=X_test.iloc[0].where(pd.notna(X_test.iloc[0]), 0.0).to_dict(),
    )


def _run_classification_suite(
    *,
    task_key: str,
    display_name: str,
    dataset_manifest: dict[str, Any],
    quality_summary: dict[str, Any],
    candidates: dict[str, tuple[Any, bool]],
    numeric_features: list[str],
    categorical_features: list[str],
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: np.ndarray,
    y_test: np.ndarray,
    selection_metric: str,
    positive_label: str,
    negative_label: str,
    sample_input: dict[str, Any],
) -> dict[str, Any]:
    _configure_mlflow(f"eip_{task_key}")
    comparisons: list[dict[str, Any]] = []
    best_name = ""
    best_score = -1.0
    best_pipeline: Pipeline | None = None
    best_run_id = ""

    for model_name, (estimator, scale_numeric) in candidates.items():
        preprocessor = build_tabular_preprocessor(
            numeric_features, categorical_features, scale_numeric=scale_numeric
        )
        pipe = Pipeline([("preprocessor", preprocessor), ("model", estimator)])

        with mlflow.start_run(run_name=f"{task_key}_{model_name}") as run:
            pipe.fit(X_train, y_train)
            preds = pipe.predict(X_test)
            probs = pipe.predict_proba(X_test)[:, 1] if hasattr(pipe, "predict_proba") else None
            metrics = compute_classification_metrics(y_test, preds, probs)

            mlflow.log_params(
                {
                    "task_key": task_key,
                    "model_name": model_name,
                    "dataset_key": dataset_manifest["key"],
                    "dataset_version": dataset_manifest["version"],
                    "train_rows": len(X_train),
                    "test_rows": len(X_test),
                }
            )
            mlflow.log_metrics(metrics)
            comparisons.append(
                {
                    "model_name": model_name,
                    "metrics": metrics,
                    "mlflow_run_id": run.info.run_id,
                }
            )

            score = metrics.get(selection_metric, metrics["f1_score"])
            if score > best_score:
                best_score = score
                best_name = model_name
                best_pipeline = pipe
                best_run_id = run.info.run_id

    assert best_pipeline is not None
    artifact_path = ARTIFACTS_DIR / f"{task_key}.joblib"
    joblib.dump(best_pipeline, artifact_path)

    feature_importance = extract_global_feature_importance(best_pipeline, X_test, top_n=12)
    with mlflow.start_run(run_id=best_run_id):
        mlflow.log_artifact(str(artifact_path))

    return {
        "task_key": task_key,
        "task_type": "classification",
        "display_name": display_name,
        "champion_model": best_name,
        "selection_metric": selection_metric,
        "champion_score": best_score,
        "mlflow_run_id": best_run_id,
        "artifact_path": f"ml_engine/artifacts/{task_key}.joblib",
        "dataset": {
            "key": dataset_manifest["key"],
            "title": dataset_manifest["title"],
            "version": dataset_manifest["version"],
            "source_name": dataset_manifest["source_name"],
            "source_url": dataset_manifest["source_url"],
            "license": dataset_manifest["license_name"],
            "row_count": dataset_manifest["row_count"],
            "limitations": dataset_manifest["limitations"],
        },
        "data_quality": quality_summary,
        "numeric_features": numeric_features,
        "categorical_features": categorical_features,
        "labels": {"positive": positive_label, "negative": negative_label},
        "sample_input": sample_input,
        "comparisons": comparisons,
        "feature_importance": feature_importance,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }


def train_productivity_regression() -> dict[str, Any]:
    """Train & compare Linear Regression, Random Forest, and Gradient Boosting regressors."""
    manifest = _load_manifest("garment_productivity")
    raw_df = pd.read_csv(RAW_DIR / manifest["local_filename"])
    df = engineer_garment_features(raw_df)
    quality = validate_dataframe(
        df,
        required_columns=["actual_productivity", "targeted_productivity", "department", "no_of_workers"],
        target_column="actual_productivity",
    )

    numeric_features = [
        "team", "targeted_productivity", "smv", "wip", "over_time", "incentive",
        "idle_time", "idle_men", "no_of_style_change", "no_of_workers",
        "month", "day_of_month", "overtime_per_worker", "wip_per_worker", "incentive_per_worker",
    ]
    categorical_features = ["quarter", "department", "day"]
    X = df[numeric_features + categorical_features].copy()
    y = df["actual_productivity"].astype(float).to_numpy()

    order = pd.to_datetime(df["date"], errors="coerce").argsort().to_numpy()
    split_idx = int(len(order) * 0.8)
    X_train, X_test = X.iloc[order[:split_idx]], X.iloc[order[split_idx:]]
    y_train, y_test = y[order[:split_idx]], y[order[split_idx:]]

    candidates = {
        "linear_regression": (LinearRegression(), True),
        "random_forest_regressor": (
            RandomForestRegressor(n_estimators=220, max_depth=12, random_state=RANDOM_SEED, n_jobs=-1),
            False,
        ),
        "gradient_boosting_regressor": (
            GradientBoostingRegressor(
                n_estimators=180,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.85,
                random_state=RANDOM_SEED,
            ),
            False,
        ),
    }

    _configure_mlflow("eip_project_productivity_regression")
    comparisons: list[dict[str, Any]] = []
    best_name = ""
    best_rmse = float("inf")
    best_pipeline: Pipeline | None = None
    best_run_id = ""

    for model_name, (estimator, scale_numeric) in candidates.items():
        preprocessor = build_tabular_preprocessor(
            numeric_features, categorical_features, scale_numeric=scale_numeric
        )
        pipe = Pipeline([("preprocessor", preprocessor), ("model", estimator)])

        with mlflow.start_run(run_name=f"productivity_{model_name}") as run:
            pipe.fit(X_train, y_train)
            preds = pipe.predict(X_test)
            metrics = compute_regression_metrics(y_test, preds)

            mlflow.log_params(
                {
                    "task_key": "project_productivity_regression",
                    "model_name": model_name,
                    "dataset_key": manifest["key"],
                    "dataset_version": manifest["version"],
                    "train_rows": len(X_train),
                    "test_rows": len(X_test),
                }
            )
            mlflow.log_metrics(metrics)
            comparisons.append(
                {
                    "model_name": model_name,
                    "metrics": metrics,
                    "mlflow_run_id": run.info.run_id,
                }
            )
            if metrics["rmse"] < best_rmse:
                best_rmse = metrics["rmse"]
                best_name = model_name
                best_pipeline = pipe
                best_run_id = run.info.run_id

    assert best_pipeline is not None
    artifact_path = ARTIFACTS_DIR / "project_productivity_regression.joblib"
    joblib.dump(best_pipeline, artifact_path)
    feature_importance = extract_global_feature_importance(best_pipeline, X_test, top_n=12)

    with mlflow.start_run(run_id=best_run_id):
        mlflow.log_artifact(str(artifact_path))

    return {
        "task_key": "project_productivity_regression",
        "task_type": "regression",
        "display_name": "Team Productivity Regressor",
        "champion_model": best_name,
        "selection_metric": "rmse",
        "champion_score": best_rmse,
        "mlflow_run_id": best_run_id,
        "artifact_path": "ml_engine/artifacts/project_productivity_regression.joblib",
        "dataset": {
            "key": manifest["key"],
            "title": manifest["title"],
            "version": manifest["version"],
            "source_name": manifest["source_name"],
            "source_url": manifest["source_url"],
            "license": manifest["license_name"],
            "row_count": manifest["row_count"],
            "limitations": manifest["limitations"],
        },
        "data_quality": summarize_quality_report(quality),
        "numeric_features": numeric_features,
        "categorical_features": categorical_features,
        "sample_input": X_test.iloc[0].where(pd.notna(X_test.iloc[0]), 0.0).to_dict(),
        "comparisons": comparisons,
        "feature_importance": feature_importance,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }


def train_forecasting_task(
    *,
    task_key: str,
    display_name: str,
    dataset_key: str,
    date_col: str,
    value_col: str,
    freq: str,
    seasonal_periods: int,
    horizon: int,
    arima_order: tuple[int, int, int],
) -> dict[str, Any]:
    """Compare Naive baseline, Exponential Smoothing, and ARIMA using chronological holdout."""
    manifest = _load_manifest(dataset_key)
    df = pd.read_csv(RAW_DIR / manifest["local_filename"])
    # Handle FRED column casing or API column names robustly.
    if date_col not in df.columns:
        date_col = df.columns[0]
    if value_col not in df.columns:
        value_col = df.columns[1]

    quality = validate_dataframe(df, required_columns=[date_col, value_col], target_column=value_col)
    series = prepare_time_series(df, date_col=date_col, value_col=value_col, freq=freq)

    train = series.iloc[:-horizon]
    test = series.iloc[-horizon:]

    _configure_mlflow(f"eip_{task_key}")
    comparisons: list[dict[str, Any]] = []
    forecasts_by_model: dict[str, list[float]] = {}

    # 1. Seasonal naive baseline.
    if len(train) >= seasonal_periods:
        naive_pred = np.tile(train.iloc[-seasonal_periods:].to_numpy(), int(np.ceil(horizon / seasonal_periods)))[:horizon]
    else:
        naive_pred = np.repeat(float(train.iloc[-1]), horizon)
    forecasts_by_model["seasonal_naive"] = [round(float(v), 2) for v in naive_pred]

    # 2. Holt-Winters Exponential Smoothing.
    ets_model = ExponentialSmoothing(
        train,
        trend="add",
        seasonal="add" if len(train) >= 2 * seasonal_periods else None,
        seasonal_periods=seasonal_periods if len(train) >= 2 * seasonal_periods else None,
    ).fit(optimized=True)
    ets_pred = np.asarray(ets_model.forecast(horizon), dtype=float)
    forecasts_by_model["exponential_smoothing"] = [round(float(v), 2) for v in ets_pred]

    # 3. ARIMA.
    arima_model = ARIMA(train, order=arima_order).fit()
    arima_pred = np.asarray(arima_model.forecast(horizon), dtype=float)
    forecasts_by_model["arima"] = [round(float(v), 2) for v in arima_pred]

    best_name = ""
    best_rmse = float("inf")
    best_run_id = ""
    for model_name, preds in forecasts_by_model.items():
        metrics = compute_forecast_metrics(test.to_numpy(), np.asarray(preds))
        with mlflow.start_run(run_name=f"{task_key}_{model_name}") as run:
            mlflow.log_params(
                {
                    "task_key": task_key,
                    "model_name": model_name,
                    "dataset_key": manifest["key"],
                    "dataset_version": manifest["version"],
                    "horizon": horizon,
                    "seasonal_periods": seasonal_periods,
                    "train_points": len(train),
                    "test_points": len(test),
                }
            )
            mlflow.log_metrics(metrics)
            comparisons.append(
                {
                    "model_name": model_name,
                    "metrics": metrics,
                    "mlflow_run_id": run.info.run_id,
                }
            )
            if metrics["rmse"] < best_rmse:
                best_rmse = metrics["rmse"]
                best_name = model_name
                best_run_id = run.info.run_id

    # Persist fitted series artifact so inference endpoint generates live future forecasts.
    artifact_payload = {
        "task_key": task_key,
        "champion_model": best_name,
        "freq": freq,
        "seasonal_periods": seasonal_periods,
        "arima_order": arima_order,
        "history_dates": [d.strftime("%Y-%m-%d") for d in series.index],
        "history_values": [round(float(v), 2) for v in series.to_numpy()],
        "backtest_dates": [d.strftime("%Y-%m-%d") for d in test.index],
        "backtest_actuals": [round(float(v), 2) for v in test.to_numpy()],
        "backtest_predictions": forecasts_by_model[best_name],
        "all_backtest_predictions": forecasts_by_model,
    }
    artifact_path = ARTIFACTS_DIR / f"{task_key}.joblib"
    joblib.dump(artifact_payload, artifact_path)

    with mlflow.start_run(run_id=best_run_id):
        mlflow.log_artifact(str(artifact_path))

    return {
        "task_key": task_key,
        "task_type": "forecasting",
        "display_name": display_name,
        "champion_model": best_name,
        "selection_metric": "rmse",
        "champion_score": best_rmse,
        "mlflow_run_id": best_run_id,
        "artifact_path": f"ml_engine/artifacts/{task_key}.joblib",
        "freq": freq,
        "horizon": horizon,
        "dataset": {
            "key": manifest["key"],
            "title": manifest["title"],
            "version": manifest["version"],
            "source_name": manifest["source_name"],
            "source_url": manifest["source_url"],
            "license": manifest["license_name"],
            "row_count": manifest["row_count"],
            "limitations": manifest["limitations"],
        },
        "data_quality": summarize_quality_report(quality),
        "comparisons": comparisons,
        "feature_importance": [],
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }


def train_all_models() -> dict[str, Any]:
    """Run all Phase 4 training pipelines and write consolidated model catalog."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {}

    print("Training 1/5: Business Classification (UCI Bank Marketing)...")
    results["business_classification"] = train_bank_marketing_classification()

    print("Training 2/5: Project Delay Risk Classification (UCI Garment Productivity)...")
    results["project_delay_prediction"] = train_project_delay_classification()

    print("Training 3/5: Team Productivity Regression (UCI Garment Productivity)...")
    results["project_productivity_regression"] = train_productivity_regression()

    print("Training 4/5: Sales Forecasting (U.S. Census Retail Sales)...")
    results["sales_forecasting"] = train_forecasting_task(
        task_key="sales_forecasting",
        display_name="Monthly Retail Sales Forecaster",
        dataset_key="us_retail_sales",
        date_col="ds",
        value_col="y",
        freq="MS",
        seasonal_periods=12,
        horizon=12,
        arima_order=(2, 1, 2),
    )

    print("Training 5/5: Customer Support Workload Forecasting (NYC 311 Daily)...")
    results["support_workload_forecasting"] = train_forecasting_task(
        task_key="support_workload_forecasting",
        display_name="Daily Support Workload Forecaster",
        dataset_key="nyc_311_workload",
        date_col="ds",
        value_col="ticket_count",
        freq="D",
        seasonal_periods=7,
        horizon=28,
        arima_order=(7, 1, 1),
    )

    mlflow_uri = _configure_mlflow("eip_catalog")
    catalog = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mlflow_tracking_uri": mlflow_uri,
        "random_seed": RANDOM_SEED,
        "models": results,
    }
    CATALOG_PATH.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"\nSaved model catalog to {CATALOG_PATH}")
    for key, info in results.items():
        print(
            f"  - {key}: champion={info['champion_model']} "
            f"({info['selection_metric']}={info['champion_score']})"
        )
    return catalog


if __name__ == "__main__":
    train_all_models()
