"""Customer notification settings and test alert endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_customer
from app.db.repository import get_repository, utc_now_iso
from app.models.schemas import AlertLogResponse, UpdateNotificationSettingsRequest
from app.monitoring.notifier import dispatch_alert

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("/settings")
async def get_notification_settings(
    customer: dict[str, Any] = Depends(get_current_customer),
) -> dict[str, Any]:
    return {
        "alert_email": customer.get("alert_email", customer["email"]),
        "alerts_enabled": bool(customer.get("alerts_enabled", True)),
        "notify_on_down": bool(customer.get("notify_on_down", True)),
        "notify_on_recovery": bool(customer.get("notify_on_recovery", True)),
        "notify_on_ssl_expiry": bool(customer.get("notify_on_ssl_expiry", True)),
        "ssl_alert_days": customer.get("ssl_alert_days", [30, 14, 7, 3, 1]),
    }


@router.put("/settings")
async def update_notification_settings(
    payload: UpdateNotificationSettingsRequest,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> dict[str, Any]:
    repo = get_repository()
    if payload.alert_email is not None:
        customer["alert_email"] = payload.alert_email.lower()
    if payload.alerts_enabled is not None:
        customer["alerts_enabled"] = payload.alerts_enabled
    if payload.notify_on_down is not None:
        customer["notify_on_down"] = payload.notify_on_down
    if payload.notify_on_recovery is not None:
        customer["notify_on_recovery"] = payload.notify_on_recovery
    if payload.notify_on_ssl_expiry is not None:
        customer["notify_on_ssl_expiry"] = payload.notify_on_ssl_expiry
    if payload.ssl_alert_days is not None:
        cleaned = sorted({int(d) for d in payload.ssl_alert_days if 1 <= int(d) <= 90}, reverse=True)
        customer["ssl_alert_days"] = cleaned or [30, 14, 7, 3, 1]

    customer["updated_at"] = utc_now_iso()
    saved = repo.save_customer(customer)
    return {
        "alert_email": saved.get("alert_email", saved["email"]),
        "alerts_enabled": bool(saved.get("alerts_enabled", True)),
        "notify_on_down": bool(saved.get("notify_on_down", True)),
        "notify_on_recovery": bool(saved.get("notify_on_recovery", True)),
        "notify_on_ssl_expiry": bool(saved.get("notify_on_ssl_expiry", True)),
        "ssl_alert_days": saved.get("ssl_alert_days", [30, 14, 7, 3, 1]),
    }


@router.post("/test", response_model=AlertLogResponse)
async def send_test_alert(
    customer: dict[str, Any] = Depends(get_current_customer),
) -> AlertLogResponse:
    repo = get_repository()
    alert = dispatch_alert(
        customer=customer,
        monitor_id="test",
        monitor_name="CloudWatchdog Test Alert",
        alert_type="TEST",
        subject="[CloudWatchdog] Test Notification",
        body_text=(
            f"Hello {customer.get('full_name', '')},\n\n"
            "This is a test alert confirming your CloudWatchdog notification channel is active."
        ),
        repo=repo,
    )
    return AlertLogResponse(**alert)
