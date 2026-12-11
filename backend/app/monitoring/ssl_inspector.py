"""TLS / SSL certificate inspector for HTTPS monitors."""

from __future__ import annotations

import asyncio
import logging
import socket
import ssl
from datetime import datetime, timezone
from typing import Any

from cryptography import x509

from app.core.ssrf import SSRFValidationError, validate_and_resolve_url
from app.db.repository import utc_now_iso

logger = logging.getLogger(__name__)


def _inspect_ssl_sync(hostname: str, port: int, timeout_seconds: float = 5.0) -> dict[str, Any]:
    """Perform a verified TLS handshake and parse the peer X.509 certificate."""
    context = ssl.create_default_context()
    checked_at = utc_now_iso()

    try:
        with (
            socket.create_connection((hostname, port), timeout=timeout_seconds) as sock,
            context.wrap_socket(sock, server_hostname=hostname) as ssock,
        ):
                der_cert = ssock.getpeercert(binary_form=True)
                if not der_cert:
                    return {
                        "valid": False,
                        "status": "ERROR",
                        "error": "No peer certificate returned.",
                        "checked_at": checked_at,
                    }
                cert = x509.load_der_x509_certificate(der_cert)
                not_after = cert.not_valid_after_utc
                now = datetime.now(timezone.utc)
                days_remaining = (not_after - now).days

                issuer = cert.issuer.rfc4514_string()
                subject = cert.subject.rfc4514_string()

                if days_remaining < 0:
                    cert_status = "EXPIRED"
                    valid = False
                elif days_remaining <= 30:
                    cert_status = "EXPIRING_SOON"
                    valid = True
                else:
                    cert_status = "VALID"
                    valid = True

                return {
                    "valid": valid,
                    "status": cert_status,
                    "issuer": issuer,
                    "subject": subject,
                    "expires_at": not_after.isoformat(),
                    "days_remaining": days_remaining,
                    "error": None,
                    "checked_at": checked_at,
                }
    except ssl.SSLCertVerificationError as exc:
        return {
            "valid": False,
            "status": "ERROR",
            "error": f"TLS verification failed: {exc.reason or exc}",
            "checked_at": checked_at,
        }
    except Exception as exc:
        return {
            "valid": False,
            "status": "ERROR",
            "error": f"SSL inspection error: {exc}",
            "checked_at": checked_at,
        }


async def inspect_ssl_for_url(url: str, timeout_seconds: float = 5.0) -> dict[str, Any]:
    """Validate URL against SSRF rules and inspect SSL certificate asynchronously."""
    if not url.lower().startswith("https://"):
        return {
            "valid": None,
            "status": "N/A",
            "error": None,
            "checked_at": utc_now_iso(),
        }

    try:
        _, hostname, port, _ = validate_and_resolve_url(url, resolve_dns=True)
    except SSRFValidationError as exc:
        return {
            "valid": False,
            "status": "ERROR",
            "error": str(exc),
            "checked_at": utc_now_iso(),
        }

    return await asyncio.to_thread(_inspect_ssl_sync, hostname, port, timeout_seconds)
