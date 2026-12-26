"""API v1 router aggregation."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    agents,
    anomaly,
    audit_logs,
    auth,
    decision,
    demo,
    documents,
    health,
    ml,
    nlp,
    organizations,
    rag,
    system,
    users,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(system.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(organizations.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(audit_logs.router)
api_v1_router.include_router(documents.router)
api_v1_router.include_router(rag.router)
api_v1_router.include_router(ml.router)
api_v1_router.include_router(nlp.router)
api_v1_router.include_router(anomaly.router)
api_v1_router.include_router(agents.router)
api_v1_router.include_router(decision.router)
api_v1_router.include_router(demo.router)
