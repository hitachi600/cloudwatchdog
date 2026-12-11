"""Incident history and alert audit log endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import get_current_customer
from app.db.repository import get_repository
from app.models.schemas import AlertLogResponse, IncidentResponse

router = APIRouter(prefix="/api", tags=["Incidents & Alerts"])


@router.get("/incidents", response_model=list[IncidentResponse])
async def list_incidents(
    limit: int = Query(default=50, ge=1, le=200),
    customer: dict[str, Any] = Depends(get_current_customer),
) -> list[IncidentResponse]:
    repo = get_repository()
    items = repo.list_incidents(customer["customer_id"], limit=limit)
    return [IncidentResponse(**i) for i in items]


@router.get("/alerts", response_model=list[AlertLogResponse])
async def list_alert_logs(
    limit: int = Query(default=50, ge=1, le=200),
    customer: dict[str, Any] = Depends(get_current_customer),
) -> list[AlertLogResponse]:
    repo = get_repository()
    items = repo.list_alert_logs(customer["customer_id"], limit=limit)
    return [AlertLogResponse(**a) for a in items]
