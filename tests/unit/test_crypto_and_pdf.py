"""Unit tests for Fernet header encryption, masking, and PDF report generation."""

from __future__ import annotations

from app.core.crypto import decrypt_headers, encrypt_headers, mask_headers
from app.reports.pdf_generator import generate_reliability_pdf


def test_header_encryption_and_masking_roundtrip():
    headers = {
        "Authorization": "Bearer super_secret_token_9876",
        "X-Api-Key": "key_123456789",
        "Accept": "application/json",
    }
    token = encrypt_headers(headers)
    assert token
    assert "super_secret_token_9876" not in token

    decrypted = decrypt_headers(token)
    assert decrypted == headers

    masked = mask_headers(decrypted)
    assert masked["Authorization"] == "••••9876"
    assert masked["X-Api-Key"] == "••••6789"
    assert masked["Accept"] == "application/json"


def test_pdf_generation_produces_valid_pdf_bytes():
    customer = {"full_name": "Alex Rivera", "company_name": "Acme Corp", "email": "alex@acme.com"}
    report = {
        "period": "weekly",
        "generated_at": "2026-12-11T07:00:00+00:00",
        "period_start": "2026-12-04T07:00:00+00:00",
        "period_end": "2026-12-11T07:00:00+00:00",
        "overall_uptime_percentage": 99.85,
        "average_response_time_ms": 142.3,
        "total_incidents": 1,
        "total_downtime_seconds": 300,
        "monitors": [
            {
                "monitor_id": "m1",
                "name": "Acme Storefront",
                "monitor_type": "website",
                "url": "https://acme.example.com",
                "uptime_percentage": 99.85,
                "total_checks": 2016,
                "failed_checks": 3,
                "avg_response_time_ms": 142.3,
                "incidents_count": 1,
                "downtime_seconds": 300,
                "ssl_days_remaining": 45,
            }
        ],
    }
    pdf_bytes = generate_reliability_pdf(customer, report)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000
