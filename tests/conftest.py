"""Shared Pytest fixtures using Moto-backed DynamoDB for realistic AWS parity."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from moto import mock_aws

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ["APP_ENV"] = "local"
os.environ["AUTH_MODE"] = "local"
os.environ["STORAGE_BACKEND"] = "dynamodb"
os.environ["MAIL_BACKEND"] = "console"
os.environ["REPORT_STORAGE"] = "local"
os.environ["AWS_REGION"] = "ap-south-1"
os.environ["DYNAMODB_TABLE_NAME"] = "cloudwatchdog_test"
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "ap-south-1"

from app.config import get_settings  # noqa: E402
from app.core.rate_limit import api_rate_limiter, auth_rate_limiter  # noqa: E402
from app.db.repository import DynamoDBRepository  # noqa: E402


@pytest.fixture(autouse=True)
def reset_caches_and_rate_limits():
    get_settings.cache_clear()
    api_rate_limiter._buckets.clear()
    auth_rate_limiter._buckets.clear()
    yield


@pytest.fixture
def ddb_repo():
    with mock_aws():
        settings = get_settings()
        repo = DynamoDBRepository(settings)
        repo.ensure_table_exists()
        yield repo
