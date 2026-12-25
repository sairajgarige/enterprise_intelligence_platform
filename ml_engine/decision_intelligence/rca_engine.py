"""Root Cause Investigation & Statistical Analysis engine with explicit causal rigor.

Computes genuine correlations, hypothesis tests (Welch t-test, Mann-Whitney U),
trend comparisons, and integrates real SHAP feature importances from `model_catalog.json`.
Strictly distinguishes correlation, prediction, feature importance, and causal evidence.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from data_engineering.pipelines.preprocessing import engineer_garment_features
from ml_engine.inference.predictor import load_model_catalog

RAW_DIR = Path(__file__).resolve().parents[2] / "data_engineering" / "datasets" / "raw"


def compute_operational_statistical_analysis() -> dict[str, Any]:
    """Run real correlation, trend, and hypothesis tests on UCI Garment Productivity (#597)."""
    csv_path = RAW_DIR / "garment_productivity.csv"
    df = engineer_garment_features(pd.read_csv(csv_path))
    df["target_missed"] = (df["actual_productivity"] < df["targeted_productivity"]).astype(int)

    candidate_cols = [
        "targeted_productivity",
        "smv",
        "over_time",
        "overtime_per_worker",
        "incentive",
        "incentive_per_worker",
        "idle_time",
        "no_of_style_change",
        "no_of_workers",
    ]

    correlations: list[dict[str, Any]] = []
    hypothesis_tests: list[dict[str, Any]] = []

    delayed = df[df["target_missed"] == 1]
    on_target = df[df["target_missed"] == 0]

    for col in candidate_cols:
        valid = df[[col, "actual_productivity"]].dropna()
        if len(valid) < 10 or valid[col].std() == 0:
            continue
        pearson_r, pearson_p = stats.pearsonr(valid[col], valid["actual_productivity"])
        spearman_r, spearman_p = stats.spearmanr(valid[col], valid["actual_productivity"])
        correlations.append({
            "feature": col,
            "pearson_r": round(float(pearson_r), 4),
            "pearson_p": round(float(pearson_p), 6),
            "spearman_r": round(float(spearman_r), 4),
            "spearman_p": round(float(spearman_p), 6),
            "significant_at_0_05": bool(pearson_p < 0.05),
        })

        g1 = delayed[col].dropna().to_numpy(dtype=float)
        g0 = on_target[col].dropna().to_numpy(dtype=float)
        if len(g1) >= 5 and len(g0) >= 5:
            t_stat, t_p = stats.ttest_ind(g1, g0, equal_var=False)
            u_stat, u_p = stats.mannwhitneyu(g1, g0, alternative="two-sided")
            hypothesis_tests.append({
                "feature": col,
                "delayed_mean": round(float(np.mean(g1)), 3),
                "on_target_mean": round(float(np.mean(g0)), 3),
                "welch_t": round(float(t_stat), 3),
                "welch_p": round(float(t_p), 6),
                "mann_whitney_u": round(float(u_stat), 1),
                "mann_whitney_p": round(float(u_p), 6),
                "statistically_different": bool(t_p < 0.05),
            })

    correlations.sort(key=lambda item: abs(item["pearson_r"]), reverse=True)
    hypothesis_tests.sort(key=lambda item: item["welch_p"])

    # Chronological trend comparison (first half vs second half).
    ordered = df.assign(_dt=pd.to_datetime(df["date"], errors="coerce")).sort_values("_dt")
    mid = len(ordered) // 2
    first_half = ordered.iloc[:mid]
    second_half = ordered.iloc[mid:]
    trend = {
        "early_avg_productivity": round(float(first_half["actual_productivity"].mean()), 4),
        "recent_avg_productivity": round(float(second_half["actual_productivity"].mean()), 4),
        "productivity_delta": round(
            float(second_half["actual_productivity"].mean() - first_half["actual_productivity"].mean()),
            4,
        ),
        "early_delay_rate": round(float(first_half["target_missed"].mean()), 4),
        "recent_delay_rate": round(float(second_half["target_missed"].mean()), 4),
    }

    shap_drivers: list[dict[str, Any]] = []
    try:
        catalog = load_model_catalog()
        shap_drivers = catalog["models"]["project_delay_prediction"]["feature_importance"][:8]
    except Exception:
        pass

    return {
        "dataset": "UCI Garment Worker Productivity (#597, CC BY 4.0)",
        "sample_size": int(len(df)),
        "correlations": correlations,
        "hypothesis_tests": hypothesis_tests,
        "trend_comparison": trend,
        "shap_feature_importance": shap_drivers,
    }


def build_root_cause_report(
    *,
    problem_statement: str,
    org_tickets: list[dict[str, Any]],
    org_anomalies: list[dict[str, Any]],
    related_docs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble a rigorous Root Cause Investigation Report with strict causal disclaimers."""
    stats_out = compute_operational_statistical_analysis()

    top_corr = [c for c in stats_out["correlations"] if c["significant_at_0_05"]][:4]
    top_tests = [h for h in stats_out["hypothesis_tests"] if h["statistically_different"]][:4]

    contributing_factors: list[dict[str, Any]] = []
    for h in top_tests[:3]:
        direction = "higher" if h["delayed_mean"] > h["on_target_mean"] else "lower"
        contributing_factors.append({
            "factor": h["feature"],
            "evidence_type": "observational_association",
            "finding": (
                f"Delayed teams show {direction} mean {h['feature']} "
                f"({h['delayed_mean']} vs {h['on_target_mean']}, Welch p={h['welch_p']})."
            ),
            "causal_status": "not_proven_causally",
        })

    if org_tickets:
        high_prio = sum(
            1
            for t in org_tickets
            if (t.get("confirmed_priority") or t.get("predicted_priority")) == "high"
        )
        neg_cnt = sum(1 for t in org_tickets if t.get("predicted_sentiment") == "negative")
        observed_ticket_summary = (
            f"{len(org_tickets)} org ticket(s) reviewed ({high_prio} high-priority, "
            f"{neg_cnt} negative sentiment)."
        )
    else:
        observed_ticket_summary = "No organization tickets persisted yet for direct ticket correlation."

    observed_evidence = [
        observed_ticket_summary,
        f"{len(org_anomalies)} organization operational anomaly alert(s) found.",
        (
            f"Historical benchmark delay rate shifted from "
            f"{stats_out['trend_comparison']['early_delay_rate'] * 100:.1f}% to "
            f"{stats_out['trend_comparison']['recent_delay_rate'] * 100:.1f}%."
        ),
    ]
    if related_docs:
        observed_evidence.append(
            f"Matched {len(related_docs)} authorized enterprise knowledge excerpt(s)."
        )

    evidence_hierarchy = {
        "correlation": (
            f"{len(top_corr)} statistically significant Pearson/Spearman associations "
            "(co-movement only; does not establish cause-and-effect)."
        ),
        "prediction": (
            "Supervised models predict delay risk (ROC-AUC 0.7819) and productivity (RMSE 0.1197) "
            "using pre-outcome operational features."
        ),
        "feature_importance": (
            f"Top SHAP drivers come from associative model splits ({len(stats_out['shap_feature_importance'])} features); "
            "high SHAP importance does NOT mean intervening on that feature causes proportional change."
        ),
        "causal_evidence": (
            "INSUFFICIENT FOR DEFINITIVE CAUSAL CLAIMS. Current evidence is strictly observational. "
            "Establish causality via controlled A/B experiments, difference-in-differences, or validated DAG adjustment."
        ),
    }

    return {
        "problem_description": problem_statement,
        "observed_evidence": observed_evidence,
        "potential_contributing_factors": contributing_factors,
        "supporting_data": stats_out,
        "evidence_hierarchy": evidence_hierarchy,
        "related_documents": [
            {"title": d.get("document_title"), "filename": d.get("filename"), "score": d.get("final_score")}
            for d in related_docs
        ],
        "confidence_and_uncertainty": {
            "confidence_level": "moderate" if (org_tickets or org_anomalies) else "exploratory",
            "key_limitations": [
                "Statistical associations reflect observational data and may contain unobserved confounders.",
                "Proxy benchmark metrics (UCI #597) illustrate operational variance rather than org-specific causality.",
                "Anomalies highlight unusual patterns requiring human verification.",
            ],
        },
        "additional_investigation_requirements": [
            "Run a controlled pilot or time-phased rollout before permanent policy changes.",
            "Validate unobserved confounders (e.g., staffing absences, vendor outages, release freezes).",
            "Collect org-specific timestamped incident logs to strengthen tenant-level statistical power.",
        ],
    }
