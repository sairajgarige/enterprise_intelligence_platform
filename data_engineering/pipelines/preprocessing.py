"""Leak-free scikit-learn preprocessing pipelines and domain feature engineering."""

from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_tabular_preprocessor(
    numeric_features: list[str],
    categorical_features: list[str],
    *,
    scale_numeric: bool = True,
) -> ColumnTransformer:
    """Build a fit-on-train-only preprocessing pipeline preventing data leakage."""
    numeric_steps: list[tuple[str, object]] = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scaler", StandardScaler()))

    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", Pipeline(steps=numeric_steps), numeric_features),
            ("cat", categorical_pipeline, categorical_features),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def engineer_garment_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer leak-free operational features for team productivity & delay modeling."""
    out = df.copy()
    out["department"] = out["department"].astype(str).str.strip().str.lower()
    out["quarter"] = out["quarter"].astype(str).str.strip()
    out["day"] = out["day"].astype(str).str.strip()

    parsed_dates = pd.to_datetime(out["date"], errors="coerce")
    out["month"] = parsed_dates.dt.month.fillna(1).astype(int)
    out["day_of_month"] = parsed_dates.dt.day.fillna(15).astype(int)

    # Derived operational load ratios (strictly pre-outcome features).
    workers = out["no_of_workers"].clip(lower=1.0)
    out["overtime_per_worker"] = out["over_time"] / workers
    out["wip_per_worker"] = out["wip"].fillna(0.0) / workers
    out["incentive_per_worker"] = out["incentive"] / workers
    return out


def prepare_time_series(
    df: pd.DataFrame,
    *,
    date_col: str,
    value_col: str,
    freq: str,
) -> pd.Series:
    """Parse, sort chronologically, resample, and fill minor gaps for forecasting."""
    ts_df = df[[date_col, value_col]].copy()
    ts_df[date_col] = pd.to_datetime(ts_df[date_col], errors="coerce")
    ts_df[value_col] = pd.to_numeric(ts_df[value_col], errors="coerce")
    ts_df = ts_df.dropna(subset=[date_col, value_col]).sort_values(date_col)
    series = ts_df.groupby(date_col)[value_col].sum().asfreq(freq)
    series = series.interpolate(method="time").ffill().bfill()
    series.name = value_col
    return series
