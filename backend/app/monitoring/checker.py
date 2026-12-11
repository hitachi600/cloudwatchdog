"""SSRF-hardened async HTTP & REST API health checker."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import get_settings
from app.core.crypto import decrypt_headers
from app.core.ssrf import SSRFValidationError, validate_and_resolve_url
from app.db.repository import utc_now_iso
from app.monitoring.ssl_inspector import inspect_ssl_for_url

logger = logging.getLogger(__name__)

MAX_INSPECT_BODY_BYTES = 131_072  # 128 KB cap to bound Lambda memory


@dataclass
class CheckOutcome:
    """Result of executing a single website/API health + SSL check."""

    checked_at: str
    is_up: bool
    status_code: int | None
    response_time_ms: float | None
    error: str | None
    ssl_info: dict[str, Any]


async def perform_monitor_check(monitor: dict[str, Any]) -> CheckOutcome:
    """Run an SSRF-guarded HTTP(S) check and optional SSL inspection for one monitor."""
    settings = get_settings()
    checked_at = utc_now_iso()
    url = monitor["url"]

    try:
        normalized_url, _, _, _ = validate_and_resolve_url(url, resolve_dns=True)
    except SSRFValidationError as exc:
        return CheckOutcome(
            checked_at=checked_at,
            is_up=False,
            status_code=None,
            response_time_ms=None,
            error=f"Blocked by SSRF policy: {exc}",
            ssl_info={"valid": False, "status": "ERROR", "error": str(exc), "checked_at": checked_at},
        )

    timeout = min(float(monitor.get("timeout_seconds", 8)), float(settings.http_check_timeout_max_seconds))
    method = monitor.get("method", "GET").upper()
    headers = {"User-Agent": "CloudWatchdog-Monitor/1.0"}
    encrypted_headers = monitor.get("encrypted_headers", "")
    if encrypted_headers:
        headers.update(decrypt_headers(encrypted_headers))

    body_content = monitor.get("request_body") if method == "POST" else None
    expected_status = int(monitor.get("expected_status_code", 200))
    expected_keyword = monitor.get("expected_keyword")

    is_up = False
    status_code: int | None = None
    response_time_ms: float | None = None
    error: str | None = None

    start = time.perf_counter()
    try:
        # Disable automatic redirects to prevent SSRF redirect bypasses to internal IPs.
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
            verify=True,
        ) as client:
            response = await client.request(
                method=method,
                url=normalized_url,
                headers=headers,
                content=body_content.encode("utf-8") if body_content else None,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            status_code = response.status_code
            response_time_ms = elapsed_ms

            if status_code != expected_status:
                error = f"Expected HTTP {expected_status}, received {status_code}."
            elif expected_keyword:
                snippet = response.text[:MAX_INSPECT_BODY_BYTES]
                if expected_keyword not in snippet:
                    error = f"Expected keyword '{expected_keyword}' not found in response."
                else:
                    is_up = True
            else:
                is_up = True
    except httpx.TimeoutException:
        response_time_ms = round((time.perf_counter() - start) * 1000.0, 2)
        error = f"Request timed out after {timeout:.0f}s."
    except httpx.RequestError as exc:
        response_time_ms = round((time.perf_counter() - start) * 1000.0, 2)
        error = f"Connection error: {exc.__class__.__name__}: {exc}"
    except Exception as exc:
        error = f"Unexpected check error: {exc}"

    ssl_info: dict[str, Any] = {"valid": None, "status": "N/A", "checked_at": checked_at}
    if monitor.get("check_ssl", True) and normalized_url.lower().startswith("https://"):
        ssl_info = await inspect_ssl_for_url(normalized_url, timeout_seconds=min(timeout, 5.0))

    return CheckOutcome(
        checked_at=checked_at,
        is_up=is_up,
        status_code=status_code,
        response_time_ms=response_time_ms,
        error=error,
        ssl_info=ssl_info,
    )
