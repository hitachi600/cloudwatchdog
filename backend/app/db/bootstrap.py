"""Database bootstrap helper for local development."""

from __future__ import annotations

import logging

from app.config import get_settings
from app.db.repository import get_repository

logger = logging.getLogger(__name__)


def init_storage() -> None:
    """Ensure local DynamoDB table exists when running in dynamodb_local mode."""
    settings = get_settings()
    repo = get_repository(settings)
    if settings.storage_backend == "dynamodb_local":
        try:
            repo.ensure_table_exists()
        except Exception as exc:
            logger.warning("Could not initialize DynamoDB Local table: %s", exc)
