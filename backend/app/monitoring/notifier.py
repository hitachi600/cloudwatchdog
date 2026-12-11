"""Email notification dispatcher supporting Console, Mailpit SMTP, Amazon SES, and Amazon SNS."""

from __future__ import annotations

import logging
import smtplib
import uuid
from email.message import EmailMessage
from typing import Any, Literal

import boto3

from app.config import get_settings
from app.db.repository import get_repository, utc_now_iso

logger = logging.getLogger(__name__)

AlertType = Literal["DOWN", "RECOVERY", "SSL_EXPIRY", "TEST"]


def _send_via_smtp(recipient: str, subject: str, body_text: str, body_html: str) -> None:
    settings = get_settings()
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.ses_sender_email
    msg["To"] = recipient
    msg.set_content(body_text)
    msg.add_alternative(body_html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as server:
        server.send_message(msg)


def _send_via_ses(recipient: str, subject: str, body_text: str, body_html: str) -> None:
    settings = get_settings()
    ses = boto3.client("ses", region_name=settings.aws_region)
    ses.send_email(
        Source=settings.ses_sender_email,
        Destination={"ToAddresses": [recipient]},
        Message={
            "Subject": {"Data": subject, "Charset": "UTF-8"},
            "Body": {
                "Text": {"Data": body_text, "Charset": "UTF-8"},
                "Html": {"Data": body_html, "Charset": "UTF-8"},
            },
        },
    )


def _send_via_sns(subject: str, body_text: str) -> None:
    settings = get_settings()
    if not settings.sns_topic_arn:
        raise RuntimeError("SNS_TOPIC_ARN is not configured.")
    sns = boto3.client("sns", region_name=settings.aws_region)
    sns.publish(TopicArn=settings.sns_topic_arn, Subject=subject[:100], Message=body_text)


def dispatch_alert(
    customer: dict[str, Any],
    monitor_id: str,
    monitor_name: str,
    alert_type: AlertType,
    subject: str,
    body_text: str,
    body_html: str | None = None,
    repo: Any | None = None,
) -> dict[str, Any]:
    """Send an alert through the configured backend and persist an alert audit log."""
    settings = get_settings()
    repository = repo or get_repository(settings)
    recipient = customer.get("alert_email") or customer.get("email", "")

    if not customer.get("alerts_enabled", True) and alert_type != "TEST":
        log_item = {
            "alert_id": str(uuid.uuid4()),
            "customer_id": customer["customer_id"],
            "monitor_id": monitor_id,
            "monitor_name": monitor_name,
            "alert_type": alert_type,
            "recipient": recipient,
            "subject": subject,
            "delivery_status": "SKIPPED",
            "message": "Alerts disabled in customer preferences.",
            "created_at": utc_now_iso(),
        }
        return repository.save_alert_log(log_item)

    html = body_html or f"<pre style='font-family:sans-serif'>{body_text}</pre>"
    delivery_status: Literal["SENT", "FAILED", "SKIPPED"] = "SENT"
    status_detail = body_text

    try:
        backend = settings.mail_backend
        if backend == "console":
            logger.info("[ALERT:%s] To=%s | Subject=%s | %s", alert_type, recipient, subject, body_text)
        elif backend == "smtp":
            _send_via_smtp(recipient, subject, body_text, html)
        elif backend == "ses":
            _send_via_ses(recipient, subject, body_text, html)
        elif backend == "sns":
            _send_via_sns(subject, body_text)
    except Exception as exc:
        logger.error("Failed delivering alert (%s): %s", settings.mail_backend, exc)
        delivery_status = "FAILED"
        status_detail = f"{body_text} (Delivery error: {exc})"

    log_item = {
        "alert_id": str(uuid.uuid4()),
        "customer_id": customer["customer_id"],
        "monitor_id": monitor_id,
        "monitor_name": monitor_name,
        "alert_type": alert_type,
        "recipient": recipient,
        "subject": subject,
        "delivery_status": delivery_status,
        "message": status_detail[:500],
        "created_at": utc_now_iso(),
    }
    return repository.save_alert_log(log_item)
