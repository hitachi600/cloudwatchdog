"""Fernet encryption utilities for protecting sensitive API monitor headers and secrets."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
from functools import lru_cache

import boto3
from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings

logger = logging.getLogger(__name__)

SENSITIVE_HEADER_KEYS = {
    "authorization",
    "x-api-key",
    "api-key",
    "x-auth-token",
    "x-access-token",
    "cookie",
    "proxy-authorization",
}


def _derive_dev_key(secret: str) -> bytes:
    """Derive a valid 32-byte URL-safe base64 Fernet key for local development only."""
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


@lru_cache
def _get_fernet() -> Fernet:
    """Load the active Fernet cipher from env, SSM Parameter Store, or local dev fallback."""
    settings = get_settings()
    key_str = settings.encryption_key.strip()

    if not key_str and settings.ssm_encryption_key_param:
        try:
            ssm = boto3.client("ssm", region_name=settings.aws_region)
            resp = ssm.get_parameter(Name=settings.ssm_encryption_key_param, WithDecryption=True)
            key_str = resp["Parameter"]["Value"].strip()
        except Exception as exc:  # pragma: no cover - AWS runtime path
            logger.error("Failed loading encryption key from SSM: %s", exc)
            raise RuntimeError("Encryption key unavailable from SSM Parameter Store.") from exc

    if not key_str:
        if settings.app_env == "prod":
            raise RuntimeError("ENCRYPTION_KEY or SSM_ENCRYPTION_KEY_PARAM must be set in prod.")
        logger.warning("Using derived local development encryption key; configure ENCRYPTION_KEY for prod.")
        return Fernet(_derive_dev_key(settings.local_jwt_secret))

    return Fernet(key_str.encode("utf-8"))


def encrypt_headers(headers: dict[str, str] | None) -> str:
    """Encrypt a dictionary of HTTP headers into an authenticated Fernet token."""
    if not headers:
        return ""
    payload = json.dumps(headers, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _get_fernet().encrypt(payload).decode("utf-8")


def decrypt_headers(token: str | None) -> dict[str, str]:
    """Decrypt a Fernet token back into a dictionary of HTTP headers."""
    if not token:
        return {}
    try:
        raw = _get_fernet().decrypt(token.encode("utf-8"))
        data = json.loads(raw.decode("utf-8"))
        return {str(k): str(v) for k, v in data.items()}
    except (InvalidToken, json.JSONDecodeError) as exc:
        logger.error("Failed to decrypt stored headers: %s", exc)
        return {}


def mask_headers(headers: dict[str, str] | None) -> dict[str, str]:
    """Mask sensitive header values before returning monitor configs to clients."""
    if not headers:
        return {}
    masked: dict[str, str] = {}
    for key, value in headers.items():
        lower_key = key.lower()
        is_sensitive = (
            lower_key in SENSITIVE_HEADER_KEYS
            or "token" in lower_key
            or "secret" in lower_key
            or "key" in lower_key
        )
        if is_sensitive:
            if len(value) > 8:
                masked[key] = f"••••{value[-4:]}"
            else:
                masked[key] = "••••••••"
        else:
            masked[key] = value
    return masked
