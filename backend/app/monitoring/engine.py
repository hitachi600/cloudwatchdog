"""Scheduled monitoring orchestrator with state-transition incident & alert deduplication."""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any

from app.db.repository import get_repository
from app.monitoring.checker import CheckOutcome, perform_monitor_check
from app.monitoring.notifier import dispatch_alert

logger = logging.getLogger(__name__)


def _compute_duration_seconds(started_iso: str, resolved_iso: str) -> int:
    try:
        started = datetime.fromisoformat(started_iso)
        resolved = datetime.fromisoformat(resolved_iso)
        return max(0, int((resolved - started).total_seconds()))
    except ValueError:
        return 0


def _apply_check_outcome(
    monitor: dict[str, Any],
    outcome: CheckOutcome,
    repo: Any,
) -> dict[str, Any]:
    """Persist check result, update monitor uptime/status, handle incidents and deduplicated alerts."""
    customer_id = monitor["customer_id"]
    monitor_id = monitor["monitor_id"]
    previous_status = monitor.get("status", "UNKNOWN")
    new_status = "UP" if outcome.is_up else "DOWN"

    # 1. Record historical check entry (with DynamoDB TTL)
    repo.record_check_result(
        {
            "monitor_id": monitor_id,
            "customer_id": customer_id,
            "checked_at": outcome.checked_at,
            "is_up": outcome.is_up,
            "status_code": outcome.status_code,
            "response_time_ms": outcome.response_time_ms,
            "error": outcome.error,
            "ssl_days_remaining": outcome.ssl_info.get("days_remaining"),
            "ssl_valid": outcome.ssl_info.get("valid"),
        }
    )

    total_checks = int(monitor.get("total_checks", 0)) + 1
    successful_checks = int(monitor.get("successful_checks", 0)) + (1 if outcome.is_up else 0)
    uptime_pct = round((successful_checks / total_checks) * 100.0, 2)

    customer = repo.get_customer_by_id(customer_id)

    # 2. State-transition incident & alert deduplication
    if new_status == "DOWN" and previous_status != "DOWN":
        incident = {
            "incident_id": str(uuid.uuid4()),
            "customer_id": customer_id,
            "monitor_id": monitor_id,
            "monitor_name": monitor["name"],
            "monitor_url": monitor["url"],
            "monitor_type": monitor.get("monitor_type", "website"),
            "status": "OPEN",
            "cause": outcome.error or "Service unreachable",
            "started_at": outcome.checked_at,
            "resolved_at": None,
            "duration_seconds": None,
        }
        repo.save_incident(incident)

        if customer and customer.get("notify_on_down", True):
            subject = f"[CloudWatchdog ALERT] {monitor['name']} is DOWN"
            body = (
                f"Monitor '{monitor['name']}' ({monitor['url']}) transitioned to DOWN at {outcome.checked_at}.\n"
                f"Cause: {incident['cause']}\n"
                f"HTTP Status: {outcome.status_code or 'N/A'}"
            )
            dispatch_alert(customer, monitor_id, monitor["name"], "DOWN", subject, body, repo=repo)

    elif new_status == "UP" and previous_status == "DOWN":
        open_incident = repo.get_open_incident_for_monitor(customer_id, monitor_id)
        duration = 0
        if open_incident:
            duration = _compute_duration_seconds(open_incident["started_at"], outcome.checked_at)
            open_incident["status"] = "RESOLVED"
            open_incident["resolved_at"] = outcome.checked_at
            open_incident["duration_seconds"] = duration
            repo.save_incident(open_incident)

        if customer and customer.get("notify_on_recovery", True):
            subject = f"[CloudWatchdog RECOVERED] {monitor['name']} is back UP"
            body = (
                f"Monitor '{monitor['name']}' ({monitor['url']}) recovered at {outcome.checked_at}.\n"
                f"Downtime duration: {duration} seconds\n"
                f"Response time: {outcome.response_time_ms} ms"
            )
            dispatch_alert(customer, monitor_id, monitor["name"], "RECOVERY", subject, body, repo=repo)

    # 3. SSL expiry threshold notification (deduplicated per threshold)
    days_remaining = outcome.ssl_info.get("days_remaining")
    last_ssl_threshold = monitor.get("last_ssl_alert_threshold")
    if customer and customer.get("notify_on_ssl_expiry", True) and days_remaining is not None:
        thresholds = sorted(customer.get("ssl_alert_days", [30, 14, 7, 3, 1]), reverse=True)
        matched_threshold = None
        for t in thresholds:
            if days_remaining <= t:
                matched_threshold = t
        if matched_threshold is not None and (last_ssl_threshold is None or matched_threshold < last_ssl_threshold):
            subject = f"[CloudWatchdog SSL] Certificate for {monitor['name']} expires in {days_remaining} day(s)"
            body = (
                f"TLS certificate for {monitor['url']} expires on {outcome.ssl_info.get('expires_at')}.\n"
                f"Days remaining: {days_remaining}"
            )
            dispatch_alert(customer, monitor_id, monitor["name"], "SSL_EXPIRY", subject, body, repo=repo)
            last_ssl_threshold = matched_threshold
        elif days_remaining > max(thresholds, default=30):
            # Certificate renewed -> reset alert marker
            last_ssl_threshold = None

    # 4. Persist updated monitor state
    updated = dict(monitor)
    updated["status"] = new_status
    updated["last_checked_at"] = outcome.checked_at
    updated["last_response_time_ms"] = outcome.response_time_ms
    updated["last_status_code"] = outcome.status_code
    updated["last_error"] = outcome.error
    updated["total_checks"] = total_checks
    updated["successful_checks"] = successful_checks
    updated["uptime_percentage"] = uptime_pct
    updated["ssl_info"] = outcome.ssl_info
    updated["last_ssl_alert_threshold"] = last_ssl_threshold
    updated["updated_at"] = outcome.checked_at
    return repo.save_monitor(updated)


async def run_single_monitor(monitor: dict[str, Any], repo: Any | None = None) -> dict[str, Any]:
    """Execute one immediate check for a monitor and update its state."""
    repository = repo or get_repository()
    outcome = await perform_monitor_check(monitor)
    return _apply_check_outcome(monitor, outcome, repository)


async def run_scheduled_checks(repo: Any | None = None, concurrency: int = 10) -> dict[str, Any]:
    """Fetch all active monitors and execute bounded-concurrency checks."""
    repository = repo or get_repository()
    monitors = repository.list_all_active_monitors()
    if not monitors:
        return {"checked": 0, "up": 0, "down": 0}

    semaphore = asyncio.Semaphore(concurrency)

    async def _bounded_check(mon: dict[str, Any]) -> tuple[dict[str, Any], CheckOutcome]:
        async with semaphore:
            return mon, await perform_monitor_check(mon)

    results = await asyncio.gather(*[_bounded_check(m) for m in monitors])
    up_count = 0
    down_count = 0
    for mon, outcome in results:
        updated = _apply_check_outcome(mon, outcome, repository)
        if updated["status"] == "UP":
            up_count += 1
        else:
            down_count += 1

    return {"checked": len(results), "up": up_count, "down": down_count}
