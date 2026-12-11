"""Unit tests for SSRF protection and URL validation."""

from __future__ import annotations

import socket

import pytest
from app.core.ssrf import SSRFValidationError, validate_and_resolve_url, validate_url_syntax


@pytest.mark.parametrize(
    "bad_url",
    [
        "ftp://example.com/file",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://user:pass@example.com",
        "http://localhost/health",
        "http://localhost.localdomain:8000",
        "http://127.0.0.1:8080/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://10.0.0.1/internal",
        "http://172.16.5.4/secret",
        "http://192.168.1.10/router",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[::ffff:169.254.169.254]/latest/meta-data/",
        "http://service.internal/metrics",
    ],
)
def test_blocks_dangerous_urls(bad_url: str):
    with pytest.raises(SSRFValidationError):
        validate_url_syntax(bad_url)


def test_blocks_dns_rebinding_to_private_ip(monkeypatch: pytest.MonkeyPatch):
    def fake_getaddrinfo(host, port, type=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    with pytest.raises(SSRFValidationError):
        validate_and_resolve_url("https://rebind-attacker.example.com/health", resolve_dns=True)


def test_allows_public_ip_resolution(monkeypatch: pytest.MonkeyPatch):
    def fake_getaddrinfo(host, port, type=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    cleaned, host, port, ips = validate_and_resolve_url("https://example.com/status", resolve_dns=True)
    assert cleaned == "https://example.com/status"
    assert host == "example.com"
    assert port == 443
    assert ips == ["93.184.216.34"]
