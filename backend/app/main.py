"""FastAPI application entrypoint for CloudWatchdog (Local + AWS Lambda)."""

from __future__ import annotations

import logging
import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache

import boto3
from botocore.exceptions import ClientError
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.rate_limit import enforce_api_rate_limit
from app.db.bootstrap import init_storage
from app.routers import (
    auth,
    dashboard,
    incidents,
    monitors,
    notifications,
    reports,
    ssl,
    status_pages,
)

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize local storage tables at startup when running in local mode."""
    init_storage()
    yield


app = FastAPI(
    title="CloudWatchdog API",
    description="Small Business Website & API Reliability Monitoring Platform",
    version="1.0.0",
    lifespan=lifespan,
    dependencies=[Depends(enforce_api_rate_limit)],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/api/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Lightweight health endpoint for smoke checks and load tests."""
    return {
        "status": "ok",
        "service": "cloudwatchdog",
        "env": settings.app_env,
        "region": settings.aws_region,
    }


app.include_router(auth.router)
app.include_router(monitors.router)
app.include_router(dashboard.router)
app.include_router(incidents.router)
app.include_router(ssl.router)
app.include_router(status_pages.router)
app.include_router(reports.router)
app.include_router(notifications.router)


@lru_cache(maxsize=64)
def _fetch_cached_asset(bucket: str, region: str, key: str) -> tuple[bytes, str] | None:
    return _fetch_s3_object(bucket, region, key)


def _fetch_s3_object(bucket: str, region: str, key: str) -> tuple[bytes, str] | None:
    s3 = boto3.client("s3", region_name=region)
    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
        body = obj["Body"].read()
        ctype = obj.get("ContentType") or mimetypes.guess_type(key)[0] or "application/octet-stream"
        return body, ctype
    except ClientError:
        return None


if settings.s3_frontend_bucket:

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> Response:
        """Serve private S3 React SPA over HTTPS when CloudFront is disabled."""
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        key = full_path.lstrip("/") or "index.html"
        if key.startswith("assets/"):
            found = _fetch_cached_asset(settings.s3_frontend_bucket, settings.aws_region, key)
        else:
            found = _fetch_s3_object(settings.s3_frontend_bucket, settings.aws_region, key)
        if found is None and "." not in key.split("/")[-1]:
            found = _fetch_s3_object(settings.s3_frontend_bucket, settings.aws_region, "index.html")
        if found is None:
            raise HTTPException(status_code=404, detail="Asset not found")
        body, content_type = found
        cache = "public, max-age=31536000, immutable" if key.startswith("assets/") else "no-cache"
        return Response(content=body, media_type=content_type, headers={"Cache-Control": cache})
