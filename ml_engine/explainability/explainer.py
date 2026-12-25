"""Global feature importance and per-prediction SHAP explainability utilities."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

logger = logging.getLogger(__name__)


def _xgb_exact_treeshap(estimator: Any, X_arr: np.ndarray) -> tuple[np.ndarray, float] | None:
    """Compute exact TreeSHAP via XGBoost's native C++ `pred_contribs=True`.

    Avoids the shap 0.49 / XGBoost 3.2 bracketed `base_score='[5E-1]'` parsing bug.
    """
    if "xgb" not in estimator.__class__.__name__.lower():
        return None
    import xgboost as xgb

    dmatrix = xgb.DMatrix(X_arr)
    contribs = np.asarray(estimator.get_booster().predict(dmatrix, pred_contribs=True), dtype=float)
    if contribs.ndim == 2:
        shap_matrix = contribs[:, :-1]
        base_value = float(np.mean(contribs[:, -1]))
        return shap_matrix, base_value
    return None


def extract_global_feature_importance(
    pipeline: Pipeline,
    X_sample: pd.DataFrame,
    *,
    top_n: int = 12,
) -> list[dict[str, float | str]]:
    """Compute global feature importances using SHAP when supported, else model coefficients."""
    preprocessor = pipeline.named_steps.get("preprocessor")
    estimator = pipeline.named_steps.get("model")
    if preprocessor is None or estimator is None:
        return []

    feature_names = list(preprocessor.get_feature_names_out())
    X_transformed = preprocessor.transform(X_sample)
    if hasattr(X_transformed, "toarray"):
        X_transformed = X_transformed.toarray()
    X_arr = np.asarray(X_transformed, dtype=float)

    # Attempt genuine SHAP computation first.
    try:
        xgb_res = _xgb_exact_treeshap(estimator, X_arr[: min(200, len(X_arr))])
        if xgb_res is not None:
            values, _ = xgb_res
        else:
            import shap

            if _is_tree_model(estimator):
                explainer = shap.TreeExplainer(estimator)
                shap_vals = explainer.shap_values(X_arr[: min(200, len(X_arr))])
            else:
                bg = X_arr[: min(100, len(X_arr))]
                explainer = shap.LinearExplainer(estimator, bg)
                shap_vals = explainer.shap_values(X_arr[: min(200, len(X_arr))])

            if isinstance(shap_vals, list):
                values = np.asarray(shap_vals[-1], dtype=float)
            else:
                values = np.asarray(shap_vals, dtype=float)
                if values.ndim == 3:
                    values = values[:, :, -1]

        mean_abs = np.mean(np.abs(values), axis=0)
        method = "shap"
    except Exception as exc:
        logger.warning("SHAP global explanation fallback to model weights: %s", exc)
        if hasattr(estimator, "feature_importances_"):
            mean_abs = np.asarray(estimator.feature_importances_, dtype=float)
            method = "feature_importances"
        elif hasattr(estimator, "coef_"):
            coef = np.asarray(estimator.coef_, dtype=float)
            mean_abs = np.abs(coef.ravel() if coef.ndim > 1 else coef)
            method = "abs_coef"
        else:
            return []

    pairs = sorted(zip(feature_names, mean_abs), key=lambda item: float(item[1]), reverse=True)
    return [
        {"feature": str(name), "importance": round(float(score), 5), "method": method}
        for name, score in pairs[:top_n]
    ]


def explain_single_prediction(
    pipeline: Pipeline,
    input_df: pd.DataFrame,
    *,
    top_n: int = 8,
) -> dict[str, Any]:
    """Produce local SHAP feature attributions for a single inference row."""
    preprocessor = pipeline.named_steps.get("preprocessor")
    estimator = pipeline.named_steps.get("model")
    if preprocessor is None or estimator is None:
        return {"method": "unavailable", "contributions": []}

    feature_names = list(preprocessor.get_feature_names_out())
    X_transformed = preprocessor.transform(input_df)
    if hasattr(X_transformed, "toarray"):
        X_transformed = X_transformed.toarray()
    X_arr = np.asarray(X_transformed, dtype=float)

    try:
        xgb_res = _xgb_exact_treeshap(estimator, X_arr)
        if xgb_res is not None:
            shap_matrix, base_val = xgb_res
            row_vals = shap_matrix[0]
        else:
            import shap

            if _is_tree_model(estimator):
                explainer = shap.TreeExplainer(estimator)
                shap_vals = explainer.shap_values(X_arr)
                expected = explainer.expected_value
            else:
                # Use zero-centered baseline in standardized feature space for fast single-row explanation.
                explainer = shap.LinearExplainer(estimator, np.zeros_like(X_arr))
                shap_vals = explainer.shap_values(X_arr)
                expected = explainer.expected_value

            if isinstance(shap_vals, list):
                row_vals = np.asarray(shap_vals[-1][0], dtype=float)
                base_val = float(np.asarray(expected).ravel()[-1])
            else:
                arr = np.asarray(shap_vals, dtype=float)
                row_vals = arr[0, :, -1] if arr.ndim == 3 else arr[0]
                base_val = float(np.asarray(expected).ravel()[-1])

        ranked = sorted(
            zip(feature_names, row_vals),
            key=lambda item: abs(float(item[1])),
            reverse=True,
        )[:top_n]
        return {
            "method": "shap",
            "base_value": round(base_val, 5),
            "contributions": [
                {"feature": str(name), "impact": round(float(val), 5)}
                for name, val in ranked
            ],
        }
    except Exception as exc:
        logger.warning("Local SHAP explanation failed: %s", exc)
        return {"method": "unavailable", "contributions": [], "note": str(exc)}


def _is_tree_model(estimator: Any) -> bool:
    cls_name = estimator.__class__.__name__.lower()
    return any(
        token in cls_name
        for token in ("forest", "tree", "boost", "xgb", "lgbm", "gradientboosting")
    )
