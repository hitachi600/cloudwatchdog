"""AWS Lambda handler invoked every 5 minutes by Amazon EventBridge."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from app.monitoring.engine import run_scheduled_checks

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    """Run all active customer monitor checks in one batched async invocation."""
    logger.info("Scheduled monitor run triggered: source=%s", event.get("source", "manual"))
    summary = asyncio.run(run_scheduled_checks())
    logger.info("Scheduled monitor run completed: %s", json.dumps(summary))
    return {"statusCode": 200, "body": summary}
