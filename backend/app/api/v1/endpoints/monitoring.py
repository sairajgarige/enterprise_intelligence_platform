"""Prometheus scrape target and authenticated ML/LLM/drift monitoring endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Response

from app.api.deps import require_permissions
from app.core.metrics import ML_MODEL_READY, render_prometheus_metrics, telemetry
from app.core.permissions import Permission
from app.models.user import User
from ml_engine.evaluation.drift import compute_dataset_drift_report
from ml_engine.inference.predictor import load_model_catalog

router = APIRouter(tags=["Monitoring & Observability"])


@router.get("/metrics", include_in_schema=False)
def prometheus_metrics() -> Response:
    """Expose Prometheus metrics in text exposition format."""
    try:
        ML_MODEL_READY.set(len(load_model_catalog().get("models", {})))
    except Exception:
        pass
    return Response(
        content=render_prometheus_metrics(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@router.get(
    "/api/v1/monitoring/summary",
    summary="Authenticated telemetry summary for ML, LLM/RAG, and runtime latency",
)
def monitoring_summary(
    _: User = Depends(require_permissions(Permission.MODELS_READ)),
) -> dict[str, Any]:
    return telemetry.snapshot()


@router.get(
    "/api/v1/monitoring/drift",
    summary="Compute real PSI and KS data drift report on versioned benchmark datasets",
)
def drift_report(
    _: User = Depends(require_permissions(Permission.MODELS_READ)),
) -> dict[str, Any]:
    return compute_dataset_drift_report()
