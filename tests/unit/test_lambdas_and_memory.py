"""Unit tests for Lambda handlers and standalone InMemoryRepository."""

from __future__ import annotations

from app.auth.local_auth import build_customer_record
from app.db.repository import InMemoryRepository
from lambdas.api_handler import handler as api_lambda_handler
from lambdas.monitor_handler import handler as monitor_lambda_handler


def test_in_memory_repository_crud():
    repo = InMemoryRepository()
    cust = build_customer_record(
        customer_id="c-mem-1",
        email="mem@example.com",
        full_name="Memory User",
        company_name="Mem Co",
        repo=repo,
    )
    repo.save_customer(cust)
    assert repo.get_customer_by_email("MEM@example.com")["customer_id"] == "c-mem-1"
    assert repo.get_customer_by_slug(cust["status_page_slug"]) is not None
    assert repo.count_customers() == 1


def test_api_lambda_health_event(ddb_repo):
    event = {
        "version": "2.0",
        "routeKey": "GET /api/health",
        "rawPath": "/api/health",
        "rawQueryString": "",
        "headers": {"host": "localhost"},
        "requestContext": {
            "http": {"method": "GET", "path": "/api/health", "sourceIp": "127.0.0.1"},
            "stage": "$default",
        },
        "isBase64Encoded": False,
    }
    response = api_lambda_handler(event, None)
    assert response["statusCode"] == 200
    assert '"status":"ok"' in response["body"]


def test_monitor_lambda_empty_run(ddb_repo):
    result = monitor_lambda_handler({"source": "aws.events"}, None)
    assert result["statusCode"] == 200
    assert result["body"] == {"checked": 0, "up": 0, "down": 0}
