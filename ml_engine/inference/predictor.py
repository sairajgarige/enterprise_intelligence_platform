"""Runtime ML inference loader for classification, regression, and forecasting artifacts."""

from __future__ import annotations

import json
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from ml_engine.explainability.explainer import explain_single_prediction

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
CATALOG_PATH = ARTIFACTS_DIR / "model_catalog.json"


@lru_cache(maxsize=1)
def load_model_catalog() -> dict[str, Any]:
    """Load the generated model registry/metrics catalog produced by `train_all.py`."""
    if not CATALOG_PATH.exists():
        raise FileNotFoundError(
            "Model catalog not found. Run `python -m ml_engine.training.train_all` first."
        )
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=16)
def _load_artifact(task_key: str) -> Any:
    path = ARTIFACTS_DIR / f"{task_key}.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Trained artifact missing for task '{task_key}': {path}")
    return joblib.load(path)


def predict_classification(task_key: str, features: dict[str, Any]) -> dict[str, Any]:
    """Run real classifier inference with local SHAP attribution."""
    start = time.perf_counter()
    catalog = load_model_catalog()
    meta = catalog["models"].get(task_key)
    if meta is None or meta["task_type"] != "classification":
        raise KeyError(f"Classification task '{task_key}' not found in catalog.")

    pipeline = _load_artifact(task_key)
    expected_cols = meta["numeric_features"] + meta["categorical_features"]
    row = {col: features.get(col, meta["sample_input"].get(col)) for col in expected_cols}
    df = pd.DataFrame([row])

    pred_int = int(pipeline.predict(df)[0])
    prob = (
        float(pipeline.predict_proba(df)[0][1])
        if hasattr(pipeline, "predict_proba")
        else float(pred_int)
    )
    confidence = prob if pred_int == 1 else (1.0 - prob)
    label = meta["labels"]["positive"] if pred_int == 1 else meta["labels"]["negative"]
    explanation = explain_single_prediction(pipeline, df, top_n=8)
    latency_ms = int((time.perf_counter() - start) * 1000.0)

    return {
        "task_key": task_key,
        "model_name": meta["champion_model"],
        "predicted_class": pred_int,
        "predicted_label": label,
        "positive_probability": round(prob, 4),
        "confidence_score": round(confidence, 4),
        "explanation": explanation,
        "latency_ms": latency_ms,
        "input_used": row,
    }


def predict_regression(task_key: str, features: dict[str, Any]) -> dict[str, Any]:
    """Run real regressor inference with local SHAP attribution."""
    start = time.perf_counter()
    catalog = load_model_catalog()
    meta = catalog["models"].get(task_key)
    if meta is None or meta["task_type"] != "regression":
        raise KeyError(f"Regression task '{task_key}' not found in catalog.")

    pipeline = _load_artifact(task_key)
    expected_cols = meta["numeric_features"] + meta["categorical_features"]
    row = {col: features.get(col, meta["sample_input"].get(col)) for col in expected_cols}
    df = pd.DataFrame([row])

    prediction = float(pipeline.predict(df)[0])
    explanation = explain_single_prediction(pipeline, df, top_n=8)
    latency_ms = int((time.perf_counter() - start) * 1000.0)

    return {
        "task_key": task_key,
        "model_name": meta["champion_model"],
        "predicted_value": round(prediction, 4),
        "explanation": explanation,
        "latency_ms": latency_ms,
        "input_used": row,
    }


def generate_forecast(task_key: str, horizon: int) -> dict[str, Any]:
    """Generate genuine future forecasts and return real historical + backtest series."""
    start = time.perf_counter()
    catalog = load_model_catalog()
    meta = catalog["models"].get(task_key)
    if meta is None or meta["task_type"] != "forecasting":
        raise KeyError(f"Forecasting task '{task_key}' not found in catalog.")

    payload = _load_artifact(task_key)
    freq = payload["freq"]
    seasonal_periods = payload["seasonal_periods"]
    champion = payload["champion_model"]

    dates = pd.to_datetime(payload["history_dates"])
    series = pd.Series(payload["history_values"], index=dates).asfreq(freq)
    series = series.interpolate(method="time").ffill().bfill()

    # Refit champion model on full historical series for true out-of-sample future forecast.
    if champion == "exponential_smoothing":
        fitted = ExponentialSmoothing(
            series,
            trend="add",
            seasonal="add" if len(series) >= 2 * seasonal_periods else None,
            seasonal_periods=seasonal_periods if len(series) >= 2 * seasonal_periods else None,
        ).fit(optimized=True)
        fc_values = np.asarray(fitted.forecast(horizon), dtype=float)
        resid_std = float(np.std(fitted.resid))
    elif champion == "arima":
        fitted = ARIMA(series, order=tuple(payload["arima_order"])).fit()
        fc_values = np.asarray(fitted.forecast(horizon), dtype=float)
        resid_std = float(np.std(fitted.resid))
    else:
        tail = series.iloc[-seasonal_periods:].to_numpy()
        fc_values = np.tile(tail, int(np.ceil(horizon / seasonal_periods)))[:horizon]
        resid_std = float(np.std(np.diff(series.to_numpy())))

    future_index = pd.date_range(start=series.index[-1], periods=horizon + 1, freq=freq)[1:]
    forecast_points = []
    for step, (dt, val) in enumerate(zip(future_index, fc_values), start=1):
        margin = 1.96 * resid_std * np.sqrt(step)
        forecast_points.append(
            {
                "date": dt.strftime("%Y-%m-%d"),
                "forecast": round(float(val), 2),
                "lower_bound": round(float(val - margin), 2),
                "upper_bound": round(float(val + margin), 2),
            }
        )

    # Return last 60 historical points for crisp chart rendering.
    tail_n = min(60, len(payload["history_dates"]))
    history_points = [
        {"date": d, "actual": v}
        for d, v in zip(payload["history_dates"][-tail_n:], payload["history_values"][-tail_n:])
    ]
    backtest_points = [
        {"date": d, "actual": a, "predicted": p}
        for d, a, p in zip(
            payload["backtest_dates"],
            payload["backtest_actuals"],
            payload["backtest_predictions"],
        )
    ]
    latency_ms = int((time.perf_counter() - start) * 1000.0)

    return {
        "task_key": task_key,
        "model_name": champion,
        "freq": freq,
        "horizon": horizon,
        "history": history_points,
        "backtest": backtest_points,
        "forecast": forecast_points,
        "dataset": meta["dataset"],
        "comparisons": meta["comparisons"],
        "latency_ms": latency_ms,
    }
