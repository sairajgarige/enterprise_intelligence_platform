"""Pydantic schemas for anomaly detection, metric analysis, and alert investigation."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class MetricPoint(BaseModel):
    timestamp: str
    value: float


class AnomalyDetectRequest(BaseModel):
    metric_name: str = Field(min_length=2, max_length=120)
    points: list[MetricPoint] = Field(min_length=12, max_length=2000)
    algorithm: Literal[
        "statistical_zscore",
        "isolation_forest",
        "local_outlier_factor",
        "one_class_svm",
        "pytorch_autoencoder",
    ] = "isolation_forest"
    threshold: float = Field(default=0.72, ge=0.1, le=0.99)
    create_alerts: bool = True


class AlertUpdateRequest(BaseModel):
    status: Literal["open", "acknowledged", "investigating", "resolved", "false_positive"] | None = None
    note: str | None = Field(default=None, min_length=1, max_length=2000)


class AnomalyAlertResponse(BaseModel):
    id: uuid.UUID
    metric_name: str
    algorithm: str
    event_timestamp: datetime
    observed_value: float
    expected_baseline: float
    expected_low: float
    expected_high: float
    anomaly_score: float
    severity: str
    status: str
    supporting_evidence: dict[str, Any]
    investigation_notes: list[dict[str, Any]]
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime
