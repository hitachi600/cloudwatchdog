"""SSL certificate monitoring endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import get_current_customer
from app.db.repository import get_repository, utc_now_iso
from app.models.schemas import MonitorResponse
from app.monitoring.ssl_inspector import inspect_ssl_for_url
from app.routers.monitors import serialize_monitor

router = APIRouter(prefix="/api/ssl", tags=["SSL Monitoring"])


@router.get("", response_model=list[MonitorResponse])
async def list_ssl_monitors(
    customer: dict[str, Any] = Depends(get_current_customer),
) -> list[MonitorResponse]:
    repo = get_repository()
    monitors = repo.list_monitors(customer["customer_id"])
    https_monitors = [m for m in monitors if m.get("url", "").lower().startswith("https://")]
    https_monitors.sort(
        key=lambda m: (
            m.get("ssl_info", {}).get("days_remaining")
            if m.get("ssl_info", {}).get("days_remaining") is not None
            else 99999
        )
    )
    return [serialize_monitor(m) for m in https_monitors]


@router.post("/{monitor_id}/inspect", response_model=MonitorResponse)
async def inspect_monitor_ssl(
    monitor_id: str,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> MonitorResponse:
    repo = get_repository()
    item = repo.get_monitor(customer["customer_id"], monitor_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found.")
    ssl_info = await inspect_ssl_for_url(item["url"])
    item["ssl_info"] = ssl_info
    item["updated_at"] = utc_now_iso()
    saved = repo.save_monitor(item)
    return serialize_monitor(saved)
