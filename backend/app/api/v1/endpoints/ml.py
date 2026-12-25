"""Predictive analytics APIs: classification, regression, forecasting, model metrics, history."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_meta, get_db_session, require_permissions
from app.core.permissions import Permission
from app.models.user import User
from app.schemas.ml import (
    ClassificationPredictRequest,
    ClassificationPredictResponse,
    ForecastRequest,
    ForecastResponse,
    PredictionHistoryItem,
    RegressionPredictRequest,
    RegressionPredictResponse,
)
from app.services.ml_service import (
    get_models_catalog_overview,
    list_org_predictions,
    run_classification_prediction,
    run_forecast_prediction,
    run_regression_prediction,
)

router = APIRouter(prefix="/ml", tags=["Predictive Analytics & ML"])


@router.get(
    "/models",
    summary="List trained ML models, evaluation metrics, comparisons, and feature importances",
)
def get_model_metrics(
    _: User = Depends(require_permissions(Permission.MODELS_READ)),
) -> dict[str, Any]:
    return get_models_catalog_overview()


@router.post(
    "/predict/classification",
    response_model=ClassificationPredictResponse,
    summary="Run real classification inference with local SHAP attribution",
)
def predict_class(
    payload: ClassificationPredictRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PREDICTIONS_CREATE)),
    db: Session = Depends(get_db_session),
) -> ClassificationPredictResponse:
    ip_address, user_agent = get_client_meta(request)
    res = run_classification_prediction(
        db,
        user=current_user,
        task_key=payload.task_key,
        features=payload.features,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return ClassificationPredictResponse(**res)


@router.post(
    "/predict/regression",
    response_model=RegressionPredictResponse,
    summary="Run real regression inference with local SHAP attribution",
)
def predict_value(
    payload: RegressionPredictRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PREDICTIONS_CREATE)),
    db: Session = Depends(get_db_session),
) -> RegressionPredictResponse:
    ip_address, user_agent = get_client_meta(request)
    res = run_regression_prediction(
        db,
        user=current_user,
        task_key=payload.task_key,
        features=payload.features,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return RegressionPredictResponse(**res)


@router.post(
    "/forecast",
    response_model=ForecastResponse,
    summary="Generate out-of-sample time-series forecasts with historical and backtest series",
)
def forecast_series(
    payload: ForecastRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.PREDICTIONS_CREATE)),
    db: Session = Depends(get_db_session),
) -> ForecastResponse:
    ip_address, user_agent = get_client_meta(request)
    res = run_forecast_prediction(
        db,
        user=current_user,
        task_key=payload.task_key,
        horizon=payload.horizon,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return ForecastResponse(**res)


@router.get(
    "/predictions",
    response_model=list[PredictionHistoryItem],
    summary="List tenant-scoped prediction history",
)
def get_predictions(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_permissions(Permission.PREDICTIONS_READ)),
    db: Session = Depends(get_db_session),
) -> list[PredictionHistoryItem]:
    rows = list_org_predictions(db, current_user, limit=limit)
    return [PredictionHistoryItem.model_validate(r, from_attributes=True) for r in rows]
