"""Unit tests for monitoring state transitions, alert deduplication, and SSL threshold alerts."""

from __future__ import annotations

from app.auth.local_auth import build_customer_record
from app.monitoring.checker import CheckOutcome
from app.monitoring.engine import _apply_check_outcome


def _seed_customer_and_monitor(ddb_repo):
    customer = build_customer_record(
        customer_id="cust-1",
        email="owner@acme.com",
        full_name="Owner",
        company_name="Acme",
        repo=ddb_repo,
    )
    ddb_repo.save_customer(customer)
    monitor = {
        "monitor_id": "mon-1",
        "customer_id": "cust-1",
        "name": "Acme API",
        "monitor_type": "api",
        "url": "https://api.acme.example.com/health",
        "method": "GET",
        "expected_status_code": 200,
        "timeout_seconds": 5,
        "check_ssl": True,
        "is_active": True,
        "status": "UNKNOWN",
        "total_checks": 0,
        "successful_checks": 0,
        "uptime_percentage": 100.0,
        "ssl_info": {"valid": None, "status": "N/A"},
        "created_at": "2026-12-11T00:00:00+00:00",
        "updated_at": "2026-12-11T00:00:00+00:00",
    }
    return ddb_repo.save_monitor(monitor)


def test_state_transition_and_duplicate_downtime_suppression(ddb_repo):
    mon = _seed_customer_and_monitor(ddb_repo)

    # 1. UP -> DOWN triggers 1 incident + 1 DOWN alert
    down_1 = CheckOutcome(
        checked_at="2026-12-11T01:00:00+00:00",
        is_up=False,
        status_code=503,
        response_time_ms=210.0,
        error="Expected HTTP 200, received 503.",
        ssl_info={"valid": True, "status": "VALID", "days_remaining": 60},
    )
    mon = _apply_check_outcome(mon, down_1, ddb_repo)
    assert mon["status"] == "DOWN"
    assert len(ddb_repo.list_incidents("cust-1")) == 1
    assert len(ddb_repo.list_alert_logs("cust-1")) == 1

    # 2. Continuous DOWN does NOT create another incident or duplicate alert
    down_2 = CheckOutcome(
        checked_at="2026-12-11T01:05:00+00:00",
        is_up=False,
        status_code=503,
        response_time_ms=190.0,
        error="Expected HTTP 200, received 503.",
        ssl_info={"valid": True, "status": "VALID", "days_remaining": 60},
    )
    mon = _apply_check_outcome(mon, down_2, ddb_repo)
    assert len(ddb_repo.list_incidents("cust-1")) == 1
    assert len(ddb_repo.list_alert_logs("cust-1")) == 1

    # 3. DOWN -> UP resolves incident (300s duration) + sends 1 RECOVERY alert
    up_1 = CheckOutcome(
        checked_at="2026-12-11T01:10:00+00:00",
        is_up=True,
        status_code=200,
        response_time_ms=95.0,
        error=None,
        ssl_info={"valid": True, "status": "VALID", "days_remaining": 60},
    )
    mon = _apply_check_outcome(mon, up_1, ddb_repo)
    assert mon["status"] == "UP"
    incidents = ddb_repo.list_incidents("cust-1")
    assert incidents[0]["status"] == "RESOLVED"
    assert incidents[0]["duration_seconds"] == 600
    alerts = ddb_repo.list_alert_logs("cust-1")
    assert len(alerts) == 2
    assert {a["alert_type"] for a in alerts} == {"DOWN", "RECOVERY"}


def test_ssl_expiry_threshold_deduplication(ddb_repo):
    mon = _seed_customer_and_monitor(ddb_repo)

    # 12 days remaining crosses threshold 14 -> sends 1 SSL alert
    check_12d = CheckOutcome(
        checked_at="2026-12-11T02:00:00+00:00",
        is_up=True,
        status_code=200,
        response_time_ms=80.0,
        error=None,
        ssl_info={
            "valid": True,
            "status": "EXPIRING_SOON",
            "days_remaining": 12,
            "expires_at": "2026-12-23T00:00:00+00:00",
        },
    )
    mon = _apply_check_outcome(mon, check_12d, ddb_repo)
    assert mon["last_ssl_alert_threshold"] == 14
    assert len(ddb_repo.list_alert_logs("cust-1")) == 1

    # 11 days remaining stays under threshold 14 -> NO duplicate alert
    check_11d = CheckOutcome(
        checked_at="2026-12-11T02:05:00+00:00",
        is_up=True,
        status_code=200,
        response_time_ms=82.0,
        error=None,
        ssl_info={
            "valid": True,
            "status": "EXPIRING_SOON",
            "days_remaining": 11,
            "expires_at": "2026-12-23T00:00:00+00:00",
        },
    )
    mon = _apply_check_outcome(mon, check_11d, ddb_repo)
    assert len(ddb_repo.list_alert_logs("cust-1")) == 1

    # 6 days remaining crosses threshold 7 -> sends 2nd SSL alert
    check_6d = CheckOutcome(
        checked_at="2026-12-11T02:10:00+00:00",
        is_up=True,
        status_code=200,
        response_time_ms=85.0,
        error=None,
        ssl_info={
            "valid": True,
            "status": "EXPIRING_SOON",
            "days_remaining": 6,
            "expires_at": "2026-12-23T00:00:00+00:00",
        },
    )
    mon = _apply_check_outcome(mon, check_6d, ddb_repo)
    assert mon["last_ssl_alert_threshold"] == 7
    assert len(ddb_repo.list_alert_logs("cust-1")) == 2
