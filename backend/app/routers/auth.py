"""Authentication and customer profile endpoints."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.dependencies import get_current_customer
from app.auth.local_auth import (
    authenticate_local_customer,
    hash_password,
    register_local_customer,
    verify_password,
)
from app.config import get_settings
from app.core.rate_limit import enforce_auth_rate_limit
from app.db.repository import get_repository, utc_now_iso
from app.models.schemas import (
    AuthResponse,
    CustomerProfile,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UpdateProfileRequest,
)
from app.monitoring.notifier import dispatch_alert

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_profile(customer: dict[str, Any]) -> CustomerProfile:
    return CustomerProfile(
        customer_id=customer["customer_id"],
        email=customer["email"],
        full_name=customer["full_name"],
        company_name=customer.get("company_name", ""),
        status_page_slug=customer["status_page_slug"],
        status_page_public=bool(customer.get("status_page_public", True)),
        status_page_title=customer.get("status_page_title", "Service Status"),
        status_page_description=customer.get("status_page_description", ""),
        alert_email=customer.get("alert_email", customer["email"]),
        alerts_enabled=bool(customer.get("alerts_enabled", True)),
        notify_on_down=bool(customer.get("notify_on_down", True)),
        notify_on_recovery=bool(customer.get("notify_on_recovery", True)),
        notify_on_ssl_expiry=bool(customer.get("notify_on_ssl_expiry", True)),
        ssl_alert_days=customer.get("ssl_alert_days", [30, 14, 7, 3, 1]),
        plan_name=customer.get("plan_name", "Pilot Free"),
        max_monitors=int(customer.get("max_monitors", 2)),
        check_interval_seconds=int(customer.get("check_interval_seconds", 300)),
        created_at=customer["created_at"],
    )


@router.get("/config")
async def get_auth_config() -> dict[str, Any]:
    """Expose public authentication mode metadata for the frontend."""
    settings = get_settings()
    return {
        "auth_mode": settings.auth_mode,
        "aws_region": settings.aws_region,
        "cognito_user_pool_id": settings.cognito_user_pool_id if settings.auth_mode == "cognito" else "",
        "cognito_client_id": settings.cognito_client_id if settings.auth_mode == "cognito" else "",
    }


@router.post("/register", response_model=AuthResponse, dependencies=[Depends(enforce_auth_rate_limit)])
async def register(payload: RegisterRequest) -> AuthResponse:
    settings = get_settings()
    if settings.auth_mode == "cognito":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration is managed via Amazon Cognito in production mode.",
        )
    token, customer = register_local_customer(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        company_name=payload.company_name,
    )
    return AuthResponse(access_token=token, customer=_to_profile(customer))


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(enforce_auth_rate_limit)])
async def login(payload: LoginRequest) -> AuthResponse:
    settings = get_settings()
    if settings.auth_mode == "cognito":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login is managed via Amazon Cognito in production mode.",
        )
    token, customer = authenticate_local_customer(payload.email, payload.password)
    return AuthResponse(access_token=token, customer=_to_profile(customer))


@router.post("/forgot-password", dependencies=[Depends(enforce_auth_rate_limit)])
async def forgot_password(payload: ForgotPasswordRequest) -> dict[str, str]:
    settings = get_settings()
    if settings.auth_mode == "cognito":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use Amazon Cognito forgot-password flow in production mode.",
        )
    repo = get_repository(settings)
    customer = repo.get_customer_by_email(payload.email)
    if customer:
        code = f"{secrets.randbelow(900000) + 100000}"
        customer["reset_code_hash"] = hash_password(code)
        customer["reset_code_expires_at"] = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        repo.save_customer(customer)
        dispatch_alert(
            customer=customer,
            monitor_id="system",
            monitor_name="CloudWatchdog Account",
            alert_type="TEST",
            subject="CloudWatchdog Password Reset Code",
            body_text=f"Your CloudWatchdog password reset code is: {code} (valid for 15 minutes).",
            repo=repo,
        )
    return {"message": "If an account exists for that email, a password reset code has been dispatched."}


@router.post("/reset-password", dependencies=[Depends(enforce_auth_rate_limit)])
async def reset_password(payload: ResetPasswordRequest) -> dict[str, str]:
    settings = get_settings()
    if settings.auth_mode == "cognito":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use Amazon Cognito confirm-forgot-password flow in production mode.",
        )
    repo = get_repository(settings)
    customer = repo.get_customer_by_email(payload.email)
    if not customer or not customer.get("reset_code_hash"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset code.")

    expires_at = customer.get("reset_code_expires_at", "")
    if not expires_at or datetime.fromisoformat(expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset code has expired.")

    if not verify_password(payload.reset_code, customer["reset_code_hash"]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset code.")

    customer["password_hash"] = hash_password(payload.new_password)
    customer.pop("reset_code_hash", None)
    customer.pop("reset_code_expires_at", None)
    customer["updated_at"] = utc_now_iso()
    repo.save_customer(customer)
    return {"message": "Password updated successfully. You can now sign in."}


@router.post("/logout")
async def logout() -> dict[str, str]:
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=CustomerProfile)
async def get_me(customer: dict[str, Any] = Depends(get_current_customer)) -> CustomerProfile:
    return _to_profile(customer)


@router.put("/me", response_model=CustomerProfile)
async def update_me(
    payload: UpdateProfileRequest,
    customer: dict[str, Any] = Depends(get_current_customer),
) -> CustomerProfile:
    repo = get_repository()
    if payload.full_name is not None:
        customer["full_name"] = payload.full_name.strip()
    if payload.company_name is not None:
        customer["company_name"] = payload.company_name.strip()
    customer["updated_at"] = utc_now_iso()
    saved = repo.save_customer(customer)
    return _to_profile(saved)
