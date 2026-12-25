"""Backend service for anomaly detection, NAB benchmark inspection, and alert management."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.models.anomaly import AnomalyAlert
from app.models.user import User
from app.services.audit_service import record_audit_event
from app.services.organization_service import enforce_org_isolation
from ml_engine.anomaly_detection.detectors import (
    ANOMALY_CATALOG_PATH,
    ARTIFACTS_DIR,
    detect_point_anomalies_in_series,
)


def get_anomaly_catalog() -> dict[str, Any]:
    if not ANOMALY_CATALOG_PATH.exists():
        raise ServiceUnavailableError(
            "Anomaly catalog missing. Run `python -m ml_engine.anomaly_detection.detectors` first."
        )
    return json.loads(ANOMALY_CATALOG_PATH.read_text(encoding="utf-8"))


def get_benchmark_series(dataset_key: str, *, tail: int = 300) -> dict[str, Any]:
    path = Path(ARTIFACTS_DIR) / f"anomaly_{dataset_key}.joblib"
    if not path.exists():
        raise NotFoundError(f"Anomaly benchmark '{dataset_key}' not found.")
    payload = joblib.load(path)
    series = payload["scored_series"]
    return {
        "dataset_key": payload["dataset_key"],
        "metric_name": payload["metric_name"],
        "champion_algorithm": payload["champion_algorithm"],
        "threshold": round(float(payload["threshold"]), 4),
        "total_points": len(series),
        "anomaly_windows": payload["anomaly_windows"],
        "series": series[-tail:],
    }


def run_detection_and_persist_alerts(
    db: Session,
    *,
    user: User,
    metric_name: str,
    points: list[dict[str, Any]],
    algorithm: str,
    threshold: float,
    create_alerts: bool,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict[str, Any]:
    result = detect_point_anomalies_in_series(
        metric_name=metric_name,
        points=points,
        algorithm=algorithm,
        threshold=threshold,
    )

    created_alerts: list[str] = []
    if create_alerts and result["anomalies"]:
        # Cap auto-created alerts per call to avoid flooding on noisy series.
        for item in result["anomalies"][:25]:
            ts = datetime.fromisoformat(item["timestamp"])
            alert = AnomalyAlert(
                organization_id=user.organization_id,
                metric_name=item["metric_name"],
                algorithm=item["algorithm"],
                event_timestamp=ts,
                observed_value=item["observed_value"],
                expected_baseline=item["expected_baseline"],
                expected_low=item["expected_low"],
                expected_high=item["expected_high"],
                anomaly_score=item["anomaly_score"],
                severity=item["severity"],
                status="open",
                supporting_evidence=item["supporting_evidence"],
                investigation_notes=[],
            )
            db.add(alert)
            db.flush()
            created_alerts.append(str(alert.id))

        record_audit_event(
            db,
            action="anomaly.detected",
            resource_type="anomaly_alerts",
            organization_id=user.organization_id,
            actor_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "metric_name": metric_name,
                "algorithm": algorithm,
                "alerts_created": len(created_alerts),
            },
            commit=True,
        )

    result["created_alert_ids"] = created_alerts
    return result


def list_org_alerts(
    db: Session,
    *,
    user: User,
    severity: str | None = None,
    status: str | None = None,
    metric_name: str | None = None,
    limit: int = 100,
) -> list[AnomalyAlert]:
    filters = [AnomalyAlert.organization_id == user.organization_id]
    if severity:
        filters.append(AnomalyAlert.severity == severity)
    if status:
        filters.append(AnomalyAlert.status == status)
    if metric_name:
        filters.append(AnomalyAlert.metric_name == metric_name)
    return list(
        db.scalars(
            select(AnomalyAlert)
            .where(*filters)
            .order_by(AnomalyAlert.event_timestamp.desc())
            .limit(limit)
        ).all()
    )


def update_alert_status(
    db: Session,
    *,
    user: User,
    alert_id: uuid.UUID,
    new_status: str | None,
    note: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AnomalyAlert:
    alert = db.get(AnomalyAlert, alert_id)
    if alert is None:
        raise NotFoundError("Alert not found.")
    enforce_org_isolation(
        db,
        actor=user,
        target_org_id=alert.organization_id,
        resource_type="anomaly_alerts",
        resource_id=str(alert.id),
        ip_address=ip_address,
        user_agent=user_agent,
    )

    now = datetime.now(timezone.utc)
    if new_status:
        alert.status = new_status
        if new_status == "acknowledged" and alert.acknowledged_at is None:
            alert.acknowledged_by_id = user.id
            alert.acknowledged_at = now
        if new_status in ("resolved", "false_positive"):
            alert.resolved_by_id = user.id
            alert.resolved_at = now

    if note:
        existing_notes = list(alert.investigation_notes or [])
        existing_notes.append({
            "author_id": str(user.id),
            "author_name": user.full_name,
            "note": note.strip(),
            "created_at": now.isoformat(),
        })
        alert.investigation_notes = existing_notes

    record_audit_event(
        db,
        action="anomaly.alert_updated",
        resource_type="anomaly_alerts",
        resource_id=str(alert.id),
        organization_id=user.organization_id,
        actor_id=user.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={"status": alert.status, "added_note": bool(note)},
        commit=True,
    )
    return alert
