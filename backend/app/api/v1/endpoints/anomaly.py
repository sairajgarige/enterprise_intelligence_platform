"""Anomaly detection, metric analysis, and alert investigation API endpoints."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_meta, get_db_session, require_permissions
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.anomaly import (
    AlertUpdateRequest,
    AnomalyAlertResponse,
    AnomalyDetectRequest,
)
from app.services.anomaly_service import (
    get_anomaly_catalog,
    get_benchmark_series,
    list_org_alerts,
    run_detection_and_persist_alerts,
    update_alert_status,
)

router = APIRouter(prefix="/anomalies", tags=["Anomaly Detection & Alerts"])


@router.get("/models", summary="NAB benchmark comparison metrics across 5 anomaly algorithms")
def get_models_summary(
    _: User = Depends(require_permissions(Permission.MODELS_READ)),
) -> dict[str, Any]:
    return get_anomaly_catalog()


@router.get("/benchmark/{dataset_key}", summary="Retrieve real scored NAB operational metric series")
def get_benchmark(
    dataset_key: str,
    tail: int = Query(default=300, ge=50, le=1000),
    _: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
) -> dict[str, Any]:
    return get_benchmark_series(dataset_key, tail=tail)


@router.post("/detect", summary="Run anomaly detection on a metric series and create alerts")
def detect_anomalies(
    payload: AnomalyDetectRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PREDICTIONS_CREATE)),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    ip_address, user_agent = get_client_meta(request)
    return run_detection_and_persist_alerts(
        db,
        user=current_user,
        metric_name=payload.metric_name,
        points=[p.model_dump() for p in payload.points],
        algorithm=payload.algorithm,
        threshold=payload.threshold,
        create_alerts=payload.create_alerts,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/alerts",
    response_model=list[AnomalyAlertResponse],
    summary="List organization-scoped anomaly alerts with severity/status filters",
)
def get_alerts(
    severity: str | None = Query(default=None),
    status: str | None = Query(default=None),
    metric_name: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(require_permissions(Permission.ANALYTICS_READ)),
    db: Session = Depends(get_db_session),
) -> list[AnomalyAlertResponse]:
    rows = list_org_alerts(
        db,
        user=current_user,
        severity=severity,
        status=status,
        metric_name=metric_name,
        limit=limit,
    )
    return [AnomalyAlertResponse.model_validate(r, from_attributes=True) for r in rows]


@router.patch(
    "/alerts/{alert_id}",
    response_model=AnomalyAlertResponse,
    summary="Acknowledge, investigate, resolve, or annotate an anomaly alert",
)
def patch_alert(
    alert_id: uuid.UUID,
    payload: AlertUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PREDICTIONS_CREATE)),
    db: Session = Depends(get_db_session),
) -> AnomalyAlertResponse:
    ip_address, user_agent = get_client_meta(request)
    alert = update_alert_status(
        db,
        user=current_user,
        alert_id=alert_id,
        new_status=payload.status,
        note=payload.note,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return AnomalyAlertResponse.model_validate(alert, from_attributes=True)
