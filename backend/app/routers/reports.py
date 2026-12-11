"""Reliability summary and downloadable PDF report endpoints."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Literal

import boto3
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.auth.dependencies import get_current_customer
from app.config import get_settings
from app.db.repository import get_repository
from app.models.schemas import ReliabilityReportResponse
from app.reports.aggregator import build_reliability_report
from app.reports.pdf_generator import generate_reliability_pdf

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/summary", response_model=ReliabilityReportResponse)
async def get_reliability_summary(
    period: Literal["daily", "weekly"] = Query(default="weekly"),
    customer: dict[str, Any] = Depends(get_current_customer),
) -> ReliabilityReportResponse:
    repo = get_repository()
    data = build_reliability_report(customer["customer_id"], period=period, repo=repo)
    return ReliabilityReportResponse(**data)


@router.get("/pdf")
async def download_reliability_pdf(
    period: Literal["daily", "weekly"] = Query(default="weekly"),
    customer: dict[str, Any] = Depends(get_current_customer),
) -> Response:
    settings = get_settings()
    repo = get_repository(settings)
    report = build_reliability_report(customer["customer_id"], period=period, repo=repo)
    pdf_bytes = generate_reliability_pdf(customer, report)

    filename = f"cloudwatchdog-{period}-report.pdf"

    # Optionally persist archive copy in S3 or local reports folder
    if settings.report_storage == "s3" and settings.s3_reports_bucket:
        try:
            s3 = boto3.client("s3", region_name=settings.aws_region)
            key = f"reports/{customer['customer_id']}/{period}-{report['generated_at'][:10]}.pdf"
            s3.put_object(
                Bucket=settings.s3_reports_bucket,
                Key=key,
                Body=pdf_bytes,
                ContentType="application/pdf",
            )
        except Exception as exc:  # pragma: no cover - AWS S3 archival non-fatal
            logger.warning("Could not archive PDF report to S3: %s", exc)
    else:
        try:
            out_dir = Path(settings.local_reports_dir) / customer["customer_id"]
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / filename).write_bytes(pdf_bytes)
        except Exception as exc:
            logger.warning("Could not write local PDF archive: %s", exc)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
