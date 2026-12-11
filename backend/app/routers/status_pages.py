"""Customer status page configuration and public status endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import get_current_customer
from app.db.repository import get_repository, utc_now_iso
from app.models.schemas import (
    IncidentResponse,
    PublicStatusMonitorItem,
    PublicStatusPageResponse,
    UpdateStatusPageSettingsRequest,
)

router = APIRouter(tags=["Status Pages"])


@router.get("/api/status-pages/settings")
async def get_status_page_settings(
    customer: dict[str, Any] = Depends(get_current_customer),
) -> dict[str, Any]:
    return {
        "status_page_slug": customer["status_page_slug"],
        "status_page_public": bool(customer.get("status_page_public", True)),
        "status_page_title": customer.get("status_page_title", "Service Status"),
        "status_page_description": customer.get("status_page_description", ""),
    }


@router.put("/api/status-pages/settings")
async def update_status_page_settings(
    payload: UpdateStatusPageSettingsRequest,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> dict[str, Any]:
    repo = get_repository()
    if payload.status_page_slug is not None:
        new_slug = payload.status_page_slug.lower()
        if new_slug != customer["status_page_slug"]:
            existing = repo.get_customer_by_slug(new_slug)
            if existing and existing["customer_id"] != customer["customer_id"]:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="That status page slug is already taken.",
                )
            customer["status_page_slug"] = new_slug

    if payload.status_page_public is not None:
        customer["status_page_public"] = payload.status_page_public
    if payload.status_page_title is not None:
        customer["status_page_title"] = payload.status_page_title.strip()
    if payload.status_page_description is not None:
        customer["status_page_description"] = payload.status_page_description.strip()

    customer["updated_at"] = utc_now_iso()
    saved = repo.save_customer(customer)
    return {
        "status_page_slug": saved["status_page_slug"],
        "status_page_public": bool(saved.get("status_page_public", True)),
        "status_page_title": saved.get("status_page_title", "Service Status"),
        "status_page_description": saved.get("status_page_description", ""),
    }


@router.get("/api/public/status/{slug}", response_model=PublicStatusPageResponse)
async def get_public_status_page(slug: str) -> PublicStatusPageResponse:
    repo = get_repository()
    customer = repo.get_customer_by_slug(slug)
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Status page not found.")
    if not customer.get("status_page_public", True):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This status page is set to private.")

    monitors = repo.list_monitors(customer["customer_id"])
    incidents = repo.list_incidents(customer["customer_id"], limit=10)

    down_count = sum(1 for m in monitors if m.get("status") == "DOWN")
    if not monitors:
        overall = "NO_MONITORS"
    elif down_count == len(monitors):
        overall = "OUTAGE"
    elif down_count > 0:
        overall = "DEGRADED"
    else:
        overall = "OPERATIONAL"

    public_monitors = [
        PublicStatusMonitorItem(
            name=m["name"],
            monitor_type=m.get("monitor_type", "website"),
            status=m.get("status", "UNKNOWN"),
            uptime_percentage=float(m.get("uptime_percentage", 100.0)),
            last_response_time_ms=m.get("last_response_time_ms"),
            last_checked_at=m.get("last_checked_at"),
        )
        for m in monitors
    ]

    return PublicStatusPageResponse(
        slug=customer["status_page_slug"],
        title=customer.get("status_page_title", "Service Status"),
        description=customer.get("status_page_description", ""),
        company_name=customer.get("company_name") or customer.get("full_name", ""),
        overall_status=overall,
        monitors=public_monitors,
        recent_incidents=[IncidentResponse(**i) for i in incidents],
        generated_at=utc_now_iso(),
    )
