"""Statistical data & model drift monitoring (Population Stability Index + KS test)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

RAW_DIR = Path(__file__).resolve().parents[2] / "data_engineering" / "datasets" / "raw"


def compute_psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    """Compute Population Stability Index (PSI) between reference and current arrays.

    Standard interpretation:
      PSI < 0.10  -> No significant drift
      0.10 - 0.25 -> Moderate drift (monitor closely)
      PSI >= 0.25 -> Significant drift (investigate / retrain)
    """
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    ref = ref[np.isfinite(ref)]
    cur = cur[np.isfinite(cur)]
    if len(ref) < 10 or len(cur) < 10:
        return 0.0

    quantiles = np.linspace(0.0, 1.0, bins + 1)
    edges = np.unique(np.quantile(ref, quantiles))
    if len(edges) < 3:
        return 0.0

    ref_counts, _ = np.histogram(ref, bins=edges)
    cur_counts, _ = np.histogram(cur, bins=edges)
    ref_pct = np.clip(ref_counts / max(1, len(ref)), 1e-4, 1.0)
    cur_pct = np.clip(cur_counts / max(1, len(cur)), 1e-4, 1.0)
    psi = float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))
    return round(max(0.0, psi), 4)


def _drift_status(psi: float) -> str:
    if psi >= 0.25:
        return "significant_drift"
    if psi >= 0.10:
        return "moderate_drift"
    return "stable"


def compute_dataset_drift_report() -> dict[str, Any]:
    """Compare early vs recent chronological slices on real datasets for genuine drift monitoring."""
    reports: list[dict[str, Any]] = []

    garment_path = RAW_DIR / "garment_productivity.csv"
    if garment_path.exists():
        df = pd.read_csv(garment_path)
        df["_dt"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.sort_values("_dt")
        mid = len(df) // 2
        ref, cur = df.iloc[:mid], df.iloc[mid:]
        for col in ("targeted_productivity", "smv", "over_time", "incentive", "actual_productivity"):
            r_vals = pd.to_numeric(ref[col], errors="coerce").dropna().to_numpy()
            c_vals = pd.to_numeric(cur[col], errors="coerce").dropna().to_numpy()
            psi = compute_psi(r_vals, c_vals)
            ks_stat, ks_p = stats.ks_2samp(r_vals, c_vals)
            reports.append({
                "dataset": "garment_productivity",
                "feature": col,
                "psi": psi,
                "ks_stat": round(float(ks_stat), 4),
                "ks_p_value": round(float(ks_p), 6),
                "status": _drift_status(psi),
            })

    ec2_path = RAW_DIR / "nab_ec2_cpu_24ae8d.csv"
    if ec2_path.exists():
        df = pd.read_csv(ec2_path)
        mid = len(df) // 2
        r_vals = pd.to_numeric(df.iloc[:mid]["value"], errors="coerce").dropna().to_numpy()
        c_vals = pd.to_numeric(df.iloc[mid:]["value"], errors="coerce").dropna().to_numpy()
        psi = compute_psi(r_vals, c_vals)
        ks_stat, ks_p = stats.ks_2samp(r_vals, c_vals)
        reports.append({
            "dataset": "nab_ec2_cpu",
            "feature": "cpu_utilization_pct",
            "psi": psi,
            "ks_stat": round(float(ks_stat), 4),
            "ks_p_value": round(float(ks_p), 6),
            "status": _drift_status(psi),
        })

    return {
        "method": "Population Stability Index (PSI) + Two-sample Kolmogorov-Smirnov test",
        "thresholds": {"stable": "< 0.10", "moderate_drift": "0.10 - 0.25", "significant_drift": ">= 0.25"},
        "features": reports,
    }
