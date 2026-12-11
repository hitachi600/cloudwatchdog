"""Single-table DynamoDB repository with full local parity."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Return ISO-8601 UTC timestamp string."""
    return utc_now().isoformat()


def _to_ddb(value: Any) -> Any:
    """Recursively convert Python floats into Decimal for DynamoDB."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, float):
        return Decimal(str(round(value, 4)))
    if isinstance(value, dict):
        return {k: _to_ddb(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_to_ddb(v) for v in value]
    return value


def _from_ddb(value: Any) -> Any:
    """Recursively convert DynamoDB Decimals back into Python int/float."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {k: _from_ddb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_ddb(v) for v in value]
    return value


class DynamoDBRepository:
    """Single-table DynamoDB data access layer."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        kwargs: dict[str, Any] = {"region_name": self.settings.aws_region}
        if self.settings.storage_backend == "dynamodb_local" and self.settings.dynamodb_endpoint_url:
            kwargs["endpoint_url"] = self.settings.dynamodb_endpoint_url
            kwargs["aws_access_key_id"] = "local"
            kwargs["aws_secret_access_key"] = "local"
        self.resource = boto3.resource("dynamodb", **kwargs)
        self.table = self.resource.Table(self.settings.dynamodb_table_name)

    def ensure_table_exists(self) -> None:
        """Create the single-table schema if missing (for local DynamoDB / test setup)."""
        client = self.resource.meta.client
        try:
            client.describe_table(TableName=self.settings.dynamodb_table_name)
            return
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ResourceNotFoundException":
                raise

        logger.info("Creating DynamoDB table %s...", self.settings.dynamodb_table_name)
        client.create_table(
            TableName=self.settings.dynamodb_table_name,
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
                {"AttributeName": "GSI1PK", "AttributeType": "S"},
                {"AttributeName": "GSI1SK", "AttributeType": "S"},
                {"AttributeName": "GSI2PK", "AttributeType": "S"},
                {"AttributeName": "GSI2SK", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "GSI1",
                    "KeySchema": [
                        {"AttributeName": "GSI1PK", "KeyType": "HASH"},
                        {"AttributeName": "GSI1SK", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                    "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
                },
                {
                    "IndexName": "GSI2",
                    "KeySchema": [
                        {"AttributeName": "GSI2PK", "KeyType": "HASH"},
                        {"AttributeName": "GSI2SK", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                    "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
                },
            ],
            ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
        )
        waiter = client.get_waiter("table_exists")
        waiter.wait(TableName=self.settings.dynamodb_table_name)

    # ------------------------------------------------------------------
    # Customer Profile & Auth Records
    # ------------------------------------------------------------------
    def get_customer_by_id(self, customer_id: str) -> dict[str, Any] | None:
        resp = self.table.get_item(Key={"PK": f"CUST#{customer_id}", "SK": "PROFILE"})
        item = resp.get("Item")
        return _from_ddb(item) if item else None

    def get_customer_by_email(self, email: str) -> dict[str, Any] | None:
        resp = self.table.query(
            IndexName="GSI1",
            KeyConditionExpression=Key("GSI1PK").eq(f"EMAIL#{email.lower()}") & Key("GSI1SK").eq("PROFILE"),
            Limit=1,
        )
        items = resp.get("Items", [])
        return _from_ddb(items[0]) if items else None

    def get_customer_by_slug(self, slug: str) -> dict[str, Any] | None:
        resp = self.table.query(
            IndexName="GSI2",
            KeyConditionExpression=Key("GSI2PK").eq(f"SLUG#{slug.lower()}") & Key("GSI2SK").eq("PROFILE"),
            Limit=1,
        )
        items = resp.get("Items", [])
        return _from_ddb(items[0]) if items else None

    def save_customer(self, customer: dict[str, Any]) -> dict[str, Any]:
        item = dict(customer)
        item["PK"] = f"CUST#{customer['customer_id']}"
        item["SK"] = "PROFILE"
        item["GSI1PK"] = f"EMAIL#{customer['email'].lower()}"
        item["GSI1SK"] = "PROFILE"
        item["GSI2PK"] = f"SLUG#{customer['status_page_slug'].lower()}"
        item["GSI2SK"] = "PROFILE"
        self.table.put_item(Item=_to_ddb(item))
        return _from_ddb(item)

    def count_customers(self) -> int:
        resp = self.table.scan(
            FilterExpression="SK = :sk",
            ExpressionAttributeValues={":sk": "PROFILE"},
            Select="COUNT",
        )
        return int(resp.get("Count", 0))

    # ------------------------------------------------------------------
    # Monitors
    # ------------------------------------------------------------------
    def list_monitors(self, customer_id: str) -> list[dict[str, Any]]:
        resp = self.table.query(
            KeyConditionExpression=Key("PK").eq(f"CUST#{customer_id}") & Key("SK").begins_with("MON#"),
        )
        items = [_from_ddb(i) for i in resp.get("Items", [])]
        items.sort(key=lambda x: x.get("created_at", ""))
        return items

    def get_monitor(self, customer_id: str, monitor_id: str) -> dict[str, Any] | None:
        resp = self.table.get_item(Key={"PK": f"CUST#{customer_id}", "SK": f"MON#{monitor_id}"})
        item = resp.get("Item")
        return _from_ddb(item) if item else None

    def save_monitor(self, monitor: dict[str, Any]) -> dict[str, Any]:
        item = dict(monitor)
        item["PK"] = f"CUST#{monitor['customer_id']}"
        item["SK"] = f"MON#{monitor['monitor_id']}"
        if monitor.get("is_active", True):
            item["GSI1PK"] = "ACTIVE_MONITORS"
            item["GSI1SK"] = f"CUST#{monitor['customer_id']}#MON#{monitor['monitor_id']}"
        else:
            item.pop("GSI1PK", None)
            item.pop("GSI1SK", None)
        self.table.put_item(Item=_to_ddb(item))
        return _from_ddb(item)

    def delete_monitor(self, customer_id: str, monitor_id: str) -> None:
        self.table.delete_item(Key={"PK": f"CUST#{customer_id}", "SK": f"MON#{monitor_id}"})

    def list_all_active_monitors(self) -> list[dict[str, Any]]:
        resp = self.table.query(
            IndexName="GSI1",
            KeyConditionExpression=Key("GSI1PK").eq("ACTIVE_MONITORS"),
        )
        return [_from_ddb(i) for i in resp.get("Items", [])]

    # ------------------------------------------------------------------
    # Check History (TTL enabled)
    # ------------------------------------------------------------------
    def record_check_result(self, check: dict[str, Any], ttl_days: int | None = None) -> dict[str, Any]:
        days = ttl_days if ttl_days is not None else self.settings.check_history_ttl_days
        expires_at = int((utc_now() + timedelta(days=days)).timestamp())
        item = dict(check)
        item["PK"] = f"MON#{check['monitor_id']}"
        item["SK"] = f"CHK#{check['checked_at']}"
        item["expires_at"] = expires_at
        self.table.put_item(Item=_to_ddb(item))
        return _from_ddb(item)

    def list_monitor_checks(
        self, monitor_id: str, limit: int = 100, since_iso: str | None = None
    ) -> list[dict[str, Any]]:
        if since_iso:
            expr = Key("PK").eq(f"MON#{monitor_id}") & Key("SK").gte(f"CHK#{since_iso}")
        else:
            expr = Key("PK").eq(f"MON#{monitor_id}") & Key("SK").begins_with("CHK#")
        resp = self.table.query(
            KeyConditionExpression=expr,
            ScanIndexForward=False,
            Limit=limit,
        )
        return [_from_ddb(i) for i in resp.get("Items", [])]

    # ------------------------------------------------------------------
    # Incidents & Alert Logs
    # ------------------------------------------------------------------
    def save_incident(self, incident: dict[str, Any]) -> dict[str, Any]:
        item = dict(incident)
        item["PK"] = f"CUST#{incident['customer_id']}"
        item["SK"] = f"INC#{incident['started_at']}#{incident['incident_id']}"
        self.table.put_item(Item=_to_ddb(item))
        return _from_ddb(item)

    def list_incidents(self, customer_id: str, limit: int = 100) -> list[dict[str, Any]]:
        resp = self.table.query(
            KeyConditionExpression=Key("PK").eq(f"CUST#{customer_id}") & Key("SK").begins_with("INC#"),
            ScanIndexForward=False,
            Limit=limit,
        )
        return [_from_ddb(i) for i in resp.get("Items", [])]

    def get_open_incident_for_monitor(self, customer_id: str, monitor_id: str) -> dict[str, Any] | None:
        incidents = self.list_incidents(customer_id, limit=50)
        for inc in incidents:
            if inc.get("monitor_id") == monitor_id and inc.get("status") == "OPEN":
                return inc
        return None

    def save_alert_log(self, alert: dict[str, Any], ttl_days: int = 90) -> dict[str, Any]:
        expires_at = int((utc_now() + timedelta(days=ttl_days)).timestamp())
        item = dict(alert)
        item["PK"] = f"CUST#{alert['customer_id']}"
        item["SK"] = f"ALT#{alert['created_at']}#{alert['alert_id']}"
        item["expires_at"] = expires_at
        self.table.put_item(Item=_to_ddb(item))
        return _from_ddb(item)

    def list_alert_logs(self, customer_id: str, limit: int = 100) -> list[dict[str, Any]]:
        resp = self.table.query(
            KeyConditionExpression=Key("PK").eq(f"CUST#{customer_id}") & Key("SK").begins_with("ALT#"),
            ScanIndexForward=False,
            Limit=limit,
        )
        return [_from_ddb(i) for i in resp.get("Items", [])]


class InMemoryRepository:
    """Zero-dependency in-memory repository mirroring DynamoDBRepository for standalone local dev."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.customers: dict[str, dict[str, Any]] = {}
        self.monitors: dict[tuple[str, str], dict[str, Any]] = {}
        self.checks: dict[str, list[dict[str, Any]]] = {}
        self.incidents: dict[str, list[dict[str, Any]]] = {}
        self.alerts: dict[str, list[dict[str, Any]]] = {}

    def ensure_table_exists(self) -> None:
        return None

    def get_customer_by_id(self, customer_id: str) -> dict[str, Any] | None:
        item = self.customers.get(customer_id)
        return dict(item) if item else None

    def get_customer_by_email(self, email: str) -> dict[str, Any] | None:
        target = email.lower()
        for item in self.customers.values():
            if item["email"].lower() == target:
                return dict(item)
        return None

    def get_customer_by_slug(self, slug: str) -> dict[str, Any] | None:
        target = slug.lower()
        for item in self.customers.values():
            if item["status_page_slug"].lower() == target:
                return dict(item)
        return None

    def save_customer(self, customer: dict[str, Any]) -> dict[str, Any]:
        self.customers[customer["customer_id"]] = dict(customer)
        return dict(customer)

    def count_customers(self) -> int:
        return len(self.customers)

    def list_monitors(self, customer_id: str) -> list[dict[str, Any]]:
        items = [dict(v) for (cid, _), v in self.monitors.items() if cid == customer_id]
        items.sort(key=lambda x: x.get("created_at", ""))
        return items

    def get_monitor(self, customer_id: str, monitor_id: str) -> dict[str, Any] | None:
        item = self.monitors.get((customer_id, monitor_id))
        return dict(item) if item else None

    def save_monitor(self, monitor: dict[str, Any]) -> dict[str, Any]:
        self.monitors[(monitor["customer_id"], monitor["monitor_id"])] = dict(monitor)
        return dict(monitor)

    def delete_monitor(self, customer_id: str, monitor_id: str) -> None:
        self.monitors.pop((customer_id, monitor_id), None)

    def list_all_active_monitors(self) -> list[dict[str, Any]]:
        return [dict(v) for v in self.monitors.values() if v.get("is_active", True)]

    def record_check_result(self, check: dict[str, Any], ttl_days: int | None = None) -> dict[str, Any]:
        bucket = self.checks.setdefault(check["monitor_id"], [])
        bucket.append(dict(check))
        return dict(check)

    def list_monitor_checks(
        self, monitor_id: str, limit: int = 100, since_iso: str | None = None
    ) -> list[dict[str, Any]]:
        bucket = self.checks.get(monitor_id, [])
        filtered = [dict(c) for c in bucket if not since_iso or c["checked_at"] >= since_iso]
        filtered.sort(key=lambda x: x["checked_at"], reverse=True)
        return filtered[:limit]

    def save_incident(self, incident: dict[str, Any]) -> dict[str, Any]:
        bucket = self.incidents.setdefault(incident["customer_id"], [])
        for idx, existing in enumerate(bucket):
            if existing["incident_id"] == incident["incident_id"]:
                bucket[idx] = dict(incident)
                return dict(incident)
        bucket.append(dict(incident))
        return dict(incident)

    def list_incidents(self, customer_id: str, limit: int = 100) -> list[dict[str, Any]]:
        bucket = [dict(i) for i in self.incidents.get(customer_id, [])]
        bucket.sort(key=lambda x: x["started_at"], reverse=True)
        return bucket[:limit]

    def get_open_incident_for_monitor(self, customer_id: str, monitor_id: str) -> dict[str, Any] | None:
        for inc in self.list_incidents(customer_id, limit=50):
            if inc.get("monitor_id") == monitor_id and inc.get("status") == "OPEN":
                return inc
        return None

    def save_alert_log(self, alert: dict[str, Any], ttl_days: int = 90) -> dict[str, Any]:
        bucket = self.alerts.setdefault(alert["customer_id"], [])
        bucket.append(dict(alert))
        return dict(alert)

    def list_alert_logs(self, customer_id: str, limit: int = 100) -> list[dict[str, Any]]:
        bucket = [dict(a) for a in self.alerts.get(customer_id, [])]
        bucket.sort(key=lambda x: x["created_at"], reverse=True)
        return bucket[:limit]


_memory_singleton: InMemoryRepository | None = None


def get_repository(settings: Settings | None = None) -> DynamoDBRepository | InMemoryRepository:
    """Factory returning the configured storage repository."""
    global _memory_singleton
    cfg = settings or get_settings()
    if cfg.storage_backend == "memory":
        if _memory_singleton is None:
            _memory_singleton = InMemoryRepository(cfg)
        return _memory_singleton
    return DynamoDBRepository(cfg)
