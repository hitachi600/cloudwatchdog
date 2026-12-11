"""Website & REST API monitor CRUD and live check execution endpoints."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.dependencies import get_current_customer
from app.core.crypto import decrypt_headers, encrypt_headers, mask_headers
from app.core.ssrf import SSRFValidationError, validate_and_resolve_url
from app.db.repository import get_repository, utc_now_iso
from app.models.schemas import (
    CheckResultResponse,
    MonitorCreateRequest,
    MonitorResponse,
    MonitorType,
    MonitorUpdateRequest,
    SSLStatusInfo,
)
from app.monitoring.engine import run_single_monitor

router = APIRouter(prefix="/api/monitors", tags=["Monitors"])


def serialize_monitor(item: dict[str, Any]) -> MonitorResponse:
    """Convert raw DynamoDB monitor dict into a safe API response (secrets masked)."""
    raw_headers = decrypt_headers(item.get("encrypted_headers", ""))
    ssl_raw = item.get("ssl_info") or {"valid": None, "status": "N/A"}
    return MonitorResponse(
        monitor_id=item["monitor_id"],
        customer_id=item["customer_id"],
        name=item["name"],
        monitor_type=item.get("monitor_type", "website"),
        url=item["url"],
        method=item.get("method", "GET"),
        masked_headers=mask_headers(raw_headers),
        has_request_body=bool(item.get("request_body")),
        expected_status_code=int(item.get("expected_status_code", 200)),
        timeout_seconds=int(item.get("timeout_seconds", 8)),
        expected_keyword=item.get("expected_keyword"),
        check_ssl=bool(item.get("check_ssl", True)),
        is_active=bool(item.get("is_active", True)),
        status=item.get("status", "UNKNOWN"),
        last_checked_at=item.get("last_checked_at"),
        last_response_time_ms=item.get("last_response_time_ms"),
        last_status_code=item.get("last_status_code"),
        last_error=item.get("last_error"),
        uptime_percentage=float(item.get("uptime_percentage", 100.0)),
        total_checks=int(item.get("total_checks", 0)),
        successful_checks=int(item.get("successful_checks", 0)),
        ssl_info=SSLStatusInfo(**ssl_raw),
        created_at=item["created_at"],
        updated_at=item["updated_at"],
    )


@router.get("", response_model=list[MonitorResponse])
async def list_monitors(
    monitor_type: MonitorType | None = Query(default=None),
    customer: dict[str, Any] = Depends(get_current_customer),
) -> list[MonitorResponse]:
    repo = get_repository()
    items = repo.list_monitors(customer["customer_id"])
    if monitor_type:
        items = [m for m in items if m.get("monitor_type") == monitor_type]
    return [serialize_monitor(m) for m in items]


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
async def create_monitor(
    payload: MonitorCreateRequest,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> MonitorResponse:
    repo = get_repository()
    existing = repo.list_monitors(customer["customer_id"])
    max_allowed = int(customer.get("max_monitors", 2))
    if len(existing) >= max_allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Monitor quota reached ({max_allowed} monitors allowed on your current plan).",
        )

    try:
        normalized_url, _, _, _ = validate_and_resolve_url(payload.url, resolve_dns=True)
    except SSRFValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    now_iso = utc_now_iso()
    monitor_id = str(uuid.uuid4())
    record: dict[str, Any] = {
        "monitor_id": monitor_id,
        "customer_id": customer["customer_id"],
        "name": payload.name.strip(),
        "monitor_type": payload.monitor_type,
        "url": normalized_url,
        "method": "GET" if payload.monitor_type == "website" else payload.method,
        "encrypted_headers": encrypt_headers(payload.headers),
        "request_body": payload.request_body if payload.method == "POST" else None,
        "expected_status_code": payload.expected_status_code,
        "timeout_seconds": payload.timeout_seconds,
        "expected_keyword": payload.expected_keyword.strip() if payload.expected_keyword else None,
        "check_ssl": payload.check_ssl,
        "is_active": payload.is_active,
        "status": "UNKNOWN",
        "total_checks": 0,
        "successful_checks": 0,
        "uptime_percentage": 100.0,
        "ssl_info": {"valid": None, "status": "N/A"},
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    saved = repo.save_monitor(record)
    return serialize_monitor(saved)


@router.get("/{monitor_id}", response_model=MonitorResponse)
async def get_monitor(
    monitor_id: str,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> MonitorResponse:
    repo = get_repository()
    item = repo.get_monitor(customer["customer_id"], monitor_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found.")
    return serialize_monitor(item)


@router.put("/{monitor_id}", response_model=MonitorResponse)
async def update_monitor(
    monitor_id: str,
    payload: MonitorUpdateRequest,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> MonitorResponse:
    repo = get_repository()
    item = repo.get_monitor(customer["customer_id"], monitor_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found.")

    if payload.url is not None:
        try:
            normalized_url, _, _, _ = validate_and_resolve_url(payload.url, resolve_dns=True)
            item["url"] = normalized_url
        except SSRFValidationError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if payload.name is not None:
        item["name"] = payload.name.strip()
    if payload.method is not None:
        item["method"] = payload.method
    if payload.headers is not None:
        item["encrypted_headers"] = encrypt_headers(payload.headers)
    if payload.request_body is not None:
        item["request_body"] = payload.request_body
    if payload.expected_status_code is not None:
        item["expected_status_code"] = payload.expected_status_code
    if payload.timeout_seconds is not None:
        item["timeout_seconds"] = payload.timeout_seconds
    if payload.expected_keyword is not None:
        item["expected_keyword"] = payload.expected_keyword.strip() or None
    if payload.check_ssl is not None:
        item["check_ssl"] = payload.check_ssl
    if payload.is_active is not None:
        item["is_active"] = payload.is_active

    item["updated_at"] = utc_now_iso()
    saved = repo.save_monitor(item)
    return serialize_monitor(saved)


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitor(
    monitor_id: str,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> None:
    repo = get_repository()
    item = repo.get_monitor(customer["customer_id"], monitor_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found.")
    repo.delete_monitor(customer["customer_id"], monitor_id)


@router.post("/{monitor_id}/check", response_model=MonitorResponse)
async def trigger_immediate_check(
    monitor_id: str,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> MonitorResponse:
    repo = get_repository()
    item = repo.get_monitor(customer["customer_id"], monitor_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found.")
    updated = await run_single_monitor(item, repo=repo)
    return serialize_monitor(updated)


@router.get("/{monitor_id}/history", response_model=list[CheckResultResponse])
async def get_monitor_history(
    monitor_id: str,
    limit: int = Query(default=60, ge=1, le=200),
    customer: dict[str, Any] = Depends(get_current_customer),
) -> list[CheckResultResponse]:
    repo = get_repository()
    item = repo.get_monitor(customer["customer_id"], monitor_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found.")
    checks = repo.list_monitor_checks(monitor_id, limit=limit)
    return [CheckResultResponse(**c) for c in checks]
