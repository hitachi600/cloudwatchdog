"""Dashboard KPIs and subscription/usage endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_customer
from app.config import get_settings
from app.db.repository import get_repository
from app.models.schemas import DashboardSummaryResponse, UsageInfoResponse
from app.reports.aggregator import compute_dashboard_summary

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    customer: dict[str, Any] = Depends(get_current_customer),
) -> DashboardSummaryResponse:
    repo = get_repository()
    summary = compute_dashboard_summary(customer["customer_id"], repo)
    return DashboardSummaryResponse(**summary)


@router.get("/usage", response_model=UsageInfoResponse)
async def get_usage_info(
    customer: dict[str, Any] = Depends(get_current_customer),
) -> UsageInfoResponse:
    settings = get_settings()
    repo = get_repository(settings)
    monitors = repo.list_monitors(customer["customer_id"])
    return UsageInfoResponse(
        plan_name=customer.get("plan_name", "Pilot Free"),
        monitors_used=len(monitors),
        monitors_limit=int(customer.get("max_monitors", settings.max_monitors_per_customer)),
        check_interval_seconds=int(customer.get("check_interval_seconds", settings.monitor_interval_seconds)),
        pilot_customer_cap=settings.max_pilot_customers,
        history_retention_days=settings.check_history_ttl_days,
        aws_region=settings.aws_region,
        estimated_monthly_footprint="~$0.04 - $0.52 / month (Serverless ap-south-1 pilot)",
    )
