"""Local authentication service (PBKDF2-SHA256 + PyJWT) for dev and test parity."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import HTTPException, status

from app.config import get_settings
from app.db.repository import get_repository, utc_now_iso


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}:{derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 salt:hash string."""
    try:
        salt_hex, hash_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return hmac.compare_digest(actual, expected)


def create_access_token(customer_id: str, email: str) -> str:
    """Issue a signed HS256 JWT for local development mode."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": customer_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expiry_minutes)).timestamp()),
        "iss": "cloudwatchdog-local",
    }
    return jwt.encode(payload, settings.local_jwt_secret, algorithm="HS256")


def decode_local_token(token: str) -> dict[str, Any]:
    """Decode and validate a local HS256 JWT."""
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.local_jwt_secret,
            algorithms=["HS256"],
            issuer="cloudwatchdog-local",
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc


def generate_unique_slug(company_or_name: str, repo: Any) -> str:
    """Create a URL-safe status page slug that does not collide with existing customers."""
    base = re.sub(r"[^a-z0-9]+", "-", company_or_name.lower()).strip("-")[:28] or "status"
    candidate = base
    if repo.get_customer_by_slug(candidate) is None:
        return candidate
    suffix = secrets.token_hex(3)
    return f"{base}-{suffix}"


def build_customer_record(
    customer_id: str,
    email: str,
    full_name: str,
    company_name: str,
    repo: Any,
    password_hash: str | None = None,
) -> dict[str, Any]:
    """Construct a canonical customer profile dictionary."""
    settings = get_settings()
    slug = generate_unique_slug(company_name or full_name or email.split("@")[0], repo)
    now_iso = utc_now_iso()
    record: dict[str, Any] = {
        "customer_id": customer_id,
        "email": email.lower(),
        "full_name": full_name.strip(),
        "company_name": company_name.strip(),
        "status_page_slug": slug,
        "status_page_public": True,
        "status_page_title": f"{(company_name or full_name).strip()} Status",
        "status_page_description": "Real-time uptime and incident telemetry powered by CloudWatchdog.",
        "alert_email": email.lower(),
        "alerts_enabled": True,
        "notify_on_down": True,
        "notify_on_recovery": True,
        "notify_on_ssl_expiry": True,
        "ssl_alert_days": [30, 14, 7, 3, 1],
        "plan_name": "Pilot Free",
        "max_monitors": settings.max_monitors_per_customer,
        "check_interval_seconds": settings.monitor_interval_seconds,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    if password_hash is not None:
        record["password_hash"] = password_hash
    return record


def register_local_customer(email: str, password: str, full_name: str, company_name: str) -> tuple[str, dict[str, Any]]:
    """Register a new local customer enforcing pilot customer cap."""
    settings = get_settings()
    repo = get_repository(settings)
    if repo.get_customer_by_email(email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    if repo.count_customers() >= settings.max_pilot_customers:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Pilot limit reached ({settings.max_pilot_customers} customers maximum).",
        )

    customer_id = str(uuid.uuid4())
    record = build_customer_record(
        customer_id=customer_id,
        email=email,
        full_name=full_name,
        company_name=company_name,
        repo=repo,
        password_hash=hash_password(password),
    )
    saved = repo.save_customer(record)
    token = create_access_token(customer_id, saved["email"])
    return token, saved


def authenticate_local_customer(email: str, password: str) -> tuple[str, dict[str, Any]]:
    """Verify email/password and issue a local JWT."""
    repo = get_repository()
    customer = repo.get_customer_by_email(email)
    if not customer or not verify_password(password, customer.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(customer["customer_id"], customer["email"])
    return token, customer
