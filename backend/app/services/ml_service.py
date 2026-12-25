"""Backend service bridging MLflow-tracked trained models with tenant-scoped DB persistence."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError, ServiceUnavailableError
from app.core.metrics import telemetry
from app.models.model_registry import ModelRegistryEntry
from app.models.prediction import Prediction
from app.models.user import User
from app.services.audit_service import record_audit_event
from ml_engine.inference.predictor import (
    generate_forecast,
    load_model_catalog,
    predict_classification,
    predict_regression,
)


def _sync_registry_entry(db: Session, user: User, task_key: str, meta: dict[str, Any]) -> ModelRegistryEntry:
    """Ensure the trained catalog model is registered inside the caller's organization registry."""
    version = str(meta["dataset"]["version"])
    existing = db.scalar(
        select(ModelRegistryEntry).where(
            ModelRegistryEntry.organization_id == user.organization_id,
            ModelRegistryEntry.name == task_key,
            ModelRegistryEntry.version == version,
        )
    )
    if existing is not None:
        return existing

    champion_metrics = next(
        (c["metrics"] for c in meta["comparisons"] if c["model_name"] == meta["champion_model"]),
        {},
    )
    entry = ModelRegistryEntry(
        organization_id=user.organization_id,
        created_by_id=user.id,
        name=task_key,
        version=version,
        task_type=meta["task_type"],
        framework=meta["champion_model"],
        stage="production",
        artifact_uri=meta["artifact_path"],
        mlflow_run_id=meta["mlflow_run_id"],
        dataset_name=meta["dataset"]["title"],
        dataset_license=meta["dataset"]["license"],
        description=meta["dataset"]["limitations"],
        metrics=champion_metrics,
        parameters={"selection_metric": meta["selection_metric"]},
    )
    db.add(entry)
    db.flush()
    return entry


def get_models_catalog_overview() -> dict[str, Any]:
    """Return full trained model catalog, comparisons, dataset lineage, and feature importances."""
    try:
        return load_model_catalog()
    except FileNotFoundError as exc:
        raise ServiceUnavailableError(str(exc)) from exc


def run_classification_prediction(
    db: Session,
    *,
    user: User,
    task_key: str,
    features: dict[str, Any],
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict[str, Any]:
    catalog = get_models_catalog_overview()
    meta = catalog["models"].get(task_key)
    if meta is None or meta["task_type"] != "classification":
        raise NotFoundError(f"Classification model '{task_key}' not found.")

    try:
        result = predict_classification(task_key, features)
    except Exception as exc:
        raise BadRequestError(f"Classification inference failed: {exc}") from exc

    reg_entry = _sync_registry_entry(db, user, task_key, meta)
    record = Prediction(
        organization_id=user.organization_id,
        model_id=reg_entry.id,
        requested_by_id=user.id,
        task_type=f"classification:{task_key}",
        input_payload=result["input_used"],
        output_payload={
            "predicted_class": result["predicted_class"],
            "predicted_label": result["predicted_label"],
            "positive_probability": result["positive_probability"],
            "model_name": result["model_name"],
        },
        explanation=result["explanation"],
        confidence_score=result["confidence_score"],
        latency_ms=result["latency_ms"],
    )
    db.add(record)
    record_audit_event(
        db,
        action="ml.prediction_created",
        resource_type="predictions",
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"task_key": task_key, "model_name": result["model_name"]},
        commit=True,
    )
    telemetry.record_ml(
        task_type="classification",
        model_name=result["model_name"],
        latency_ms=float(result["latency_ms"]),
    )
    return {
        "prediction_id": record.id,
        "task_key": result["task_key"],
        "model_name": result["model_name"],
        "predicted_class": result["predicted_class"],
        "predicted_label": result["predicted_label"],
        "positive_probability": result["positive_probability"],
        "confidence_score": result["confidence_score"],
        "explanation": result["explanation"],
        "latency_ms": result["latency_ms"],
    }


def run_regression_prediction(
    db: Session,
    *,
    user: User,
    task_key: str,
    features: dict[str, Any],
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict[str, Any]:
    catalog = get_models_catalog_overview()
    meta = catalog["models"].get(task_key)
    if meta is None or meta["task_type"] != "regression":
        raise NotFoundError(f"Regression model '{task_key}' not found.")

    try:
        result = predict_regression(task_key, features)
    except Exception as exc:
        raise BadRequestError(f"Regression inference failed: {exc}") from exc

    reg_entry = _sync_registry_entry(db, user, task_key, meta)
    record = Prediction(
        organization_id=user.organization_id,
        model_id=reg_entry.id,
        requested_by_id=user.id,
        task_type=f"regression:{task_key}",
        input_payload=result["input_used"],
        output_payload={
            "predicted_value": result["predicted_value"],
            "model_name": result["model_name"],
        },
        explanation=result["explanation"],
        confidence_score=None,
        latency_ms=result["latency_ms"],
    )
    db.add(record)
    record_audit_event(
        db,
        action="ml.prediction_created",
        resource_type="predictions",
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"task_key": task_key, "model_name": result["model_name"]},
        commit=True,
    )
    return {
        "prediction_id": record.id,
        "task_key": result["task_key"],
        "model_name": result["model_name"],
        "predicted_value": result["predicted_value"],
        "explanation": result["explanation"],
        "latency_ms": result["latency_ms"],
    }


def run_forecast_prediction(
    db: Session,
    *,
    user: User,
    task_key: str,
    horizon: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict[str, Any]:
    catalog = get_models_catalog_overview()
    meta = catalog["models"].get(task_key)
    if meta is None or meta["task_type"] != "forecasting":
        raise NotFoundError(f"Forecasting model '{task_key}' not found.")

    try:
        result = generate_forecast(task_key, horizon)
    except Exception as exc:
        raise BadRequestError(f"Forecast generation failed: {exc}") from exc

    reg_entry = _sync_registry_entry(db, user, task_key, meta)
    record = Prediction(
        organization_id=user.organization_id,
        model_id=reg_entry.id,
        requested_by_id=user.id,
        task_type=f"forecasting:{task_key}",
        input_payload={"horizon": horizon, "freq": result["freq"]},
        output_payload={
            "model_name": result["model_name"],
            "forecast_points": len(result["forecast"]),
            "next_value": result["forecast"][0]["forecast"] if result["forecast"] else None,
        },
        explanation=None,
        confidence_score=None,
        latency_ms=result["latency_ms"],
    )
    db.add(record)
    record_audit_event(
        db,
        action="ml.forecast_generated",
        resource_type="predictions",
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"task_key": task_key, "horizon": horizon, "model_name": result["model_name"]},
        commit=True,
    )
    return {"prediction_id": record.id, **result}


def list_org_predictions(db: Session, user: User, limit: int = 50) -> list[Prediction]:
    """Return prediction history strictly scoped to the caller's organization."""
    return list(
        db.scalars(
            select(Prediction)
            .where(Prediction.organization_id == user.organization_id)
            .order_by(Prediction.created_at.desc())
            .limit(limit)
        ).all()
    )
