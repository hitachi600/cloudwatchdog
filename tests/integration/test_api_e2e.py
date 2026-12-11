"""End-to-end API integration tests against Moto-backed DynamoDB."""

from __future__ import annotations

import socket

import pytest
from app.main import app
from app.monitoring.checker import CheckOutcome
from fastapi.testclient import TestClient


@pytest.fixture
def client(ddb_repo):
    return TestClient(app)


def _mock_public_dns(monkeypatch: pytest.MonkeyPatch):
    def fake_getaddrinfo(host, port, type=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)


def test_full_saas_lifecycle_and_tenant_isolation(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    _mock_public_dns(monkeypatch)

    # 1. Health check
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # 2. Register Customer A
    reg_a = client.post(
        "/api/auth/register",
        json={
            "email": "alice@alpha.io",
            "password": "StrongPassword123",
            "full_name": "Alice Alpha",
            "company_name": "Alpha Commerce",
        },
    )
    assert reg_a.status_code == 200
    token_a = reg_a.json()["access_token"]
    slug_a = reg_a.json()["customer"]["status_page_slug"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # 3. Register Customer B
    reg_b = client.post(
        "/api/auth/register",
        json={
            "email": "bob@beta.io",
            "password": "StrongPassword123",
            "full_name": "Bob Beta",
            "company_name": "Beta Labs",
        },
    )
    assert reg_b.status_code == 200
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # 4. SSRF rejection via API
    ssrf_resp = client.post(
        "/api/monitors",
        headers=headers_a,
        json={"name": "Metadata Probe", "monitor_type": "website", "url": "http://169.254.169.254/latest/meta-data/"},
    )
    assert ssrf_resp.status_code == 400

    # 5. Create Website Monitor + API Monitor (encrypted headers masked)
    mon_web = client.post(
        "/api/monitors",
        headers=headers_a,
        json={
            "name": "Alpha Storefront",
            "monitor_type": "website",
            "url": "https://alpha.example.com",
            "expected_status_code": 200,
        },
    )
    assert mon_web.status_code == 201
    mon_web_id = mon_web.json()["monitor_id"]

    mon_api = client.post(
        "/api/monitors",
        headers=headers_a,
        json={
            "name": "Alpha Checkout API",
            "monitor_type": "api",
            "url": "https://api.alpha.example.com/v1/health",
            "method": "POST",
            "headers": {"Authorization": "Bearer secret_live_key_9999"},
            "request_body": '{"ping": true}',
            "expected_status_code": 200,
        },
    )
    assert mon_api.status_code == 201
    assert mon_api.json()["masked_headers"]["Authorization"] == "••••9999"

    # 6. Quota enforcement (max 2 monitors per pilot customer)
    mon_3rd = client.post(
        "/api/monitors",
        headers=headers_a,
        json={"name": "Third Monitor", "monitor_type": "website", "url": "https://extra.example.com"},
    )
    assert mon_3rd.status_code == 403

    # 7. Tenant isolation: Bob cannot read or delete Alice's monitor
    assert client.get(f"/api/monitors/{mon_web_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/monitors/{mon_web_id}", headers=headers_b).status_code == 404

    # 8. Trigger mocked live check on Alice's monitor
    async def fake_check(_monitor):
        return CheckOutcome(
            checked_at="2026-12-11T05:00:00+00:00",
            is_up=True,
            status_code=200,
            response_time_ms=112.4,
            error=None,
            ssl_info={
                "valid": True,
                "status": "VALID",
                "days_remaining": 75,
                "expires_at": "2027-02-24T00:00:00+00:00",
            },
        )

    monkeypatch.setattr("app.monitoring.engine.perform_monitor_check", fake_check)
    chk = client.post(f"/api/monitors/{mon_web_id}/check", headers=headers_a)
    assert chk.status_code == 200
    assert chk.json()["status"] == "UP"
    assert chk.json()["last_response_time_ms"] == 112.4

    # 9. Dashboard reflects real checked monitor
    dash = client.get("/api/dashboard/summary", headers=headers_a)
    assert dash.status_code == 200
    assert dash.json()["total_websites"] == 1
    assert dash.json()["total_apis"] == 1
    assert dash.json()["healthy_services"] == 1

    # 10. Public Status Page + Private toggle
    pub = client.get(f"/api/public/status/{slug_a}")
    assert pub.status_code == 200
    assert pub.json()["overall_status"] == "OPERATIONAL"

    client.put("/api/status-pages/settings", headers=headers_a, json={"status_page_public": False})
    priv = client.get(f"/api/public/status/{slug_a}")
    assert priv.status_code == 403

    # 11. Weekly Report & PDF export
    rep = client.get("/api/reports/summary?period=weekly", headers=headers_a)
    assert rep.status_code == 200
    assert rep.json()["overall_uptime_percentage"] == 100.0

    pdf_resp = client.get("/api/reports/pdf?period=weekly", headers=headers_a)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

    # 12. Test Notification
    test_alert = client.post("/api/notifications/test", headers=headers_a)
    assert test_alert.status_code == 200
    assert test_alert.json()["delivery_status"] == "SENT"
