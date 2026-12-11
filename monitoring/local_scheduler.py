"""Local 5-minute scheduler mirroring AWS EventBridge for Docker & local dev."""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

# Allow running from repository root or monitoring/
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.db.bootstrap import init_storage  # noqa: E402
from app.monitoring.engine import run_scheduled_checks  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [scheduler] %(message)s")
logger = logging.getLogger("cloudwatchdog.scheduler")


async def main() -> None:
    settings = get_settings()
    init_storage()
    interval = int(os.getenv("MONITOR_INTERVAL_SECONDS", settings.monitor_interval_seconds))
    logger.info("CloudWatchdog local scheduler started (interval=%ss)", interval)
    while True:
        try:
            summary = await run_scheduled_checks()
            logger.info("Cycle complete: %s", summary)
        except Exception as exc:
            logger.exception("Monitor cycle failed: %s", exc)
        await asyncio.sleep(interval)


if __name__ == "__main__":
    asyncio.run(main())
