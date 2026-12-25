"""Pydantic schemas for predictive analytics, forecasting, model metrics, and history."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ClassificationPredictRequest(BaseModel):
    """Run binary classification inference on a documented trained model."""

    task_key: str = Field(default="business_classification", max_length=100)
    features: dict[str, Any]


class ClassificationPredictResponse(BaseModel):
    prediction_id: uuid.UUID
    task_key: str
    model_name: str
    predicted_class: int
    predicted_label: str
    positive_probability: float
    confidence_score: float
    explanation: dict[str, Any]
    latency_ms: int


class RegressionPredictRequest(BaseModel):
    """Run regression inference on a documented trained model."""

    task_key: str = Field(default="project_productivity_regression", max_length=100)
    features: dict[str, Any]


class RegressionPredictResponse(BaseModel):
    prediction_id: uuid.UUID
    task_key: str
    model_name: str
    predicted_value: float
    explanation: dict[str, Any]
    latency_ms: int


class ForecastRequest(BaseModel):
    """Generate future time-series forecast points from a trained forecasting model."""

    task_key: str = Field(default="sales_forecasting", max_length=100)
    horizon: int = Field(default=12, ge=1, le=90)


class ForecastResponse(BaseModel):
    prediction_id: uuid.UUID
    task_key: str
    model_name: str
    freq: str
    horizon: int
    history: list[dict[str, Any]]
    backtest: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    dataset: dict[str, Any]
    comparisons: list[dict[str, Any]]
    latency_ms: int


class PredictionHistoryItem(BaseModel):
    """Persisted tenant-scoped prediction audit record."""

    id: uuid.UUID
    task_type: str
    model_id: uuid.UUID | None = None
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    explanation: dict[str, Any] | None = None
    confidence_score: float | None = None
    latency_ms: int | None = None
    created_at: datetime
