"""Dataset validation, missing-value inspection, and outlier diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class DataQualityReport:
    """Structured quality report produced before ML training."""

    row_count: int
    column_count: int
    duplicate_rows: int
    missing_by_column: dict[str, int] = field(default_factory=dict)
    outlier_counts_iqr: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def validate_dataframe(
    df: pd.DataFrame,
    *,
    required_columns: list[str],
    target_column: str | None = None,
    min_rows: int = 30,
) -> DataQualityReport:
    """Validate schema completeness, row counts, nulls, duplicates, and IQR outliers."""
    if df.empty:
        raise ValueError("Dataset is empty.")
    missing_cols = [c for c in required_columns if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {missing_cols}")
    if len(df) < min_rows:
        raise ValueError(f"Dataset has {len(df)} rows; minimum required is {min_rows}.")

    warnings: list[str] = []
    if target_column is not None:
        if target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' not found.")
        target_nulls = int(df[target_column].isna().sum())
        if target_nulls > 0:
            warnings.append(f"Target column '{target_column}' contains {target_nulls} missing values.")

    missing_by_col = {str(col): int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0}
    duplicates = int(df.duplicated().sum())
    if duplicates > 0:
        warnings.append(f"Detected {duplicates} exact duplicate rows.")

    outliers: dict[str, int] = {}
    for col in df.select_dtypes(include=[np.number]).columns:
        series = df[col].dropna()
        if len(series) < 8:
            continue
        q1, q3 = float(series.quantile(0.25)), float(series.quantile(0.75))
        iqr = q3 - q1
        if iqr == 0.0:
            continue
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        count = int(((series < low) | (series > high)).sum())
        if count > 0:
            outliers[str(col)] = count

    return DataQualityReport(
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        duplicate_rows=duplicates,
        missing_by_column=missing_by_col,
        outlier_counts_iqr=outliers,
        warnings=warnings,
    )


def summarize_quality_report(report: DataQualityReport) -> dict[str, Any]:
    """Serialize a DataQualityReport for MLflow parameter/artifact logging."""
    return {
        "row_count": report.row_count,
        "column_count": report.column_count,
        "duplicate_rows": report.duplicate_rows,
        "missing_by_column": report.missing_by_column,
        "outlier_counts_iqr": report.outlier_counts_iqr,
        "warnings": report.warnings,
    }
