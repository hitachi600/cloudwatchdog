"""SSRF protection and strict URL validation utilities."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.config import get_settings

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata",
    "metadata.google.internal",
    "metadata.aws.internal",
    "instance-data",
}
BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".arpa")

EXTRA_BLOCKED_NETWORKS = [
    ipaddress.ip_network("100.64.0.0/10"),  # CGNAT (RFC 6598)
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local / AWS IMDSv1 & v2
    ipaddress.ip_network("192.0.0.0/24"),   # IETF Protocol Assignments
    ipaddress.ip_network("198.18.0.0/15"),  # Benchmarking
    ipaddress.ip_network("fd00:ec2::254/128"),  # AWS IPv6 IMDS
]


class SSRFValidationError(ValueError):
    """Raised when a URL fails syntax, DNS, or private-network SSRF checks."""


def _check_ip_allowed(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    """Reject non-public, private, loopback, link-local, or cloud-metadata IPs."""
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        _check_ip_allowed(ip_obj.ipv4_mapped)

    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or not ip_obj.is_global
    ):
        raise SSRFValidationError(f"Target IP address '{ip_obj}' is not publicly routable.")

    for net in EXTRA_BLOCKED_NETWORKS:
        if ip_obj in net:
            raise SSRFValidationError(f"Target IP address '{ip_obj}' falls inside a blocked network.")


def validate_url_syntax(url: str) -> tuple[str, str, int]:
    """Validate URL format, scheme, credentials, port, and static hostname rules.

    Returns (normalized_url, hostname, port).
    """
    if not url or not isinstance(url, str):
        raise SSRFValidationError("URL must be a non-empty string.")

    cleaned = url.strip()
    if len(cleaned) > 2048:
        raise SSRFValidationError("URL exceeds maximum length of 2048 characters.")

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise SSRFValidationError("Only http:// and https:// URLs are permitted.")
    if parsed.username or parsed.password:
        raise SSRFValidationError("URLs containing embedded credentials are not permitted.")
    if not parsed.hostname:
        raise SSRFValidationError("URL must include a valid hostname.")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(BLOCKED_SUFFIXES):
        raise SSRFValidationError(f"Hostname '{hostname}' is blocked by security policy.")

    try:
        port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    except ValueError as exc:
        raise SSRFValidationError("URL contains an invalid port.") from exc

    if not (1 <= port <= 65535):
        raise SSRFValidationError("Port must be between 1 and 65535.")

    # If hostname is a literal IP, check it immediately before DNS lookup
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        settings = get_settings()
        if not settings.allow_private_targets_in_test:
            _check_ip_allowed(ip_literal)

    return cleaned, hostname, port


def validate_and_resolve_url(url: str, resolve_dns: bool = True) -> tuple[str, str, int, list[str]]:
    """Validate URL syntax and resolve DNS to ensure no target IPs are internal/private.

    Called both on monitor creation/update and right before every outbound HTTP/TLS check
    to mitigate DNS rebinding and SSRF bypasses.
    """
    cleaned, hostname, port = validate_url_syntax(url)
    settings = get_settings()

    if not resolve_dns:
        return cleaned, hostname, port, []

    try:
        addr_infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFValidationError(f"DNS resolution failed for '{hostname}': {exc}") from exc

    resolved_ips: list[str] = []
    for info in addr_infos:
        sockaddr = info[4]
        ip_str = sockaddr[0].split("%")[0]
        if ip_str not in resolved_ips:
            resolved_ips.append(ip_str)
        if not settings.allow_private_targets_in_test:
            ip_obj = ipaddress.ip_address(ip_str)
            _check_ip_allowed(ip_obj)

    if not resolved_ips:
        raise SSRFValidationError(f"No IP addresses resolved for '{hostname}'.")

    return cleaned, hostname, port, resolved_ips
