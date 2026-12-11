"""Lightweight sliding-window rate limiter for local FastAPI and single-instance protection."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory per-key sliding window rate limiter (complemented by API Gateway throttling on AWS)."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        """Raise HTTP 429 if the key exceeds allowed request rate."""
        now = time.monotonic()
        bucket = self._buckets[key]
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait a moment and retry.",
            )
        bucket.append(now)


api_rate_limiter = SlidingWindowRateLimiter(max_requests=180, window_seconds=60)
auth_rate_limiter = SlidingWindowRateLimiter(max_requests=25, window_seconds=60)


async def enforce_api_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing per-IP request limits."""
    client_ip = request.client.host if request.client else "unknown"
    api_rate_limiter.check(f"api:{client_ip}")


async def enforce_auth_rate_limit(request: Request) -> None:
    """Stricter rate limit for authentication endpoints."""
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"auth:{client_ip}")
