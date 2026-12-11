"""Pydantic v2 request and response schemas for CloudWatchdog."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Auth & Customer Profile
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=80)
    company_name: str = Field(default="", max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_code: str = Field(min_length=4, max_length=32)
    new_password: str = Field(min_length=8, max_length=128)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    customer: CustomerProfile


class CustomerProfile(BaseModel):
    customer_id: str
    email: EmailStr
    full_name: str
    company_name: str = ""
    status_page_slug: str
    status_page_public: bool = True
    status_page_title: str = "Service Status"
    status_page_description: str = "Real-time uptime and incident telemetry."
    alert_email: str = ""
    alerts_enabled: bool = True
    notify_on_down: bool = True
    notify_on_recovery: bool = True
    notify_on_ssl_expiry: bool = True
    ssl_alert_days: list[int] = Field(default_factory=lambda: [30, 14, 7, 3, 1])
    plan_name: str = "Pilot Free"
    max_monitors: int = 2
    check_interval_seconds: int = 300
    created_at: str


class UpdateProfileRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=80)
    company_name: str | None = Field(default=None, max_length=100)


class UpdateNotificationSettingsRequest(BaseModel):
    alert_email: EmailStr | None = None
    alerts_enabled: bool | None = None
    notify_on_down: bool | None = None
    notify_on_recovery: bool | None = None
    notify_on_ssl_expiry: bool | None = None
    ssl_alert_days: list[int] | None = None


class UpdateStatusPageSettingsRequest(BaseModel):
    status_page_slug: str | None = Field(default=None, min_length=3, max_length=48, pattern=r"^[a-z0-9-]+$")
    status_page_public: bool | None = None
    status_page_title: str | None = Field(default=None, min_length=2, max_length=100)
    status_page_description: str | None = Field(default=None, max_length=300)


# ---------------------------------------------------------------------------
# Monitors (Website & API)
# ---------------------------------------------------------------------------
MonitorType = Literal["website", "api"]
HttpMethod = Literal["GET", "POST"]
MonitorStatus = Literal["UP", "DOWN", "UNKNOWN"]


class MonitorCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    monitor_type: MonitorType = "website"
    url: str = Field(min_length=8, max_length=2048)
    method: HttpMethod = "GET"
    headers: dict[str, str] = Field(default_factory=dict)
    request_body: str | None = Field(default=None, max_length=16384)
    expected_status_code: int = Field(default=200, ge=100, le=599)
    timeout_seconds: int = Field(default=8, ge=1, le=10)
    expected_keyword: str | None = Field(default=None, max_length=200)
    check_ssl: bool = True
    is_active: bool = True

    @field_validator("headers")
    @classmethod
    def validate_headers(cls, value: dict[str, str]) -> dict[str, str]:
        if len(value) > 15:
            raise ValueError("A maximum of 15 custom headers is allowed.")
        cleaned: dict[str, str] = {}
        for k, v in value.items():
            key = k.strip()
            if not key or len(key) > 100 or "\n" in key or "\r" in key:
                raise ValueError(f"Invalid header name: {k!r}")
            val = str(v)
            if len(val) > 2048 or "\n" in val or "\r" in val:
                raise ValueError(f"Invalid header value for {key!r}")
            cleaned[key] = val
        return cleaned


class MonitorUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    url: str | None = Field(default=None, min_length=8, max_length=2048)
    method: HttpMethod | None = None
    headers: dict[str, str] | None = None
    request_body: str | None = Field(default=None, max_length=16384)
    expected_status_code: int | None = Field(default=None, ge=100, le=599)
    timeout_seconds: int | None = Field(default=None, ge=1, le=10)
    expected_keyword: str | None = Field(default=None, max_length=200)
    check_ssl: bool | None = None
    is_active: bool | None = None


class SSLStatusInfo(BaseModel):
    valid: bool | None = None
    status: Literal["VALID", "EXPIRING_SOON", "EXPIRED", "ERROR", "N/A"] = "N/A"
    issuer: str | None = None
    subject: str | None = None
    expires_at: str | None = None
    days_remaining: int | None = None
    error: str | None = None
    checked_at: str | None = None


class MonitorResponse(BaseModel):
    monitor_id: str
    customer_id: str
    name: str
    monitor_type: MonitorType
    url: str
    method: HttpMethod
    masked_headers: dict[str, str] = Field(default_factory=dict)
    has_request_body: bool = False
    expected_status_code: int
    timeout_seconds: int
    expected_keyword: str | None = None
    check_ssl: bool
    is_active: bool
    status: MonitorStatus = "UNKNOWN"
    last_checked_at: str | None = None
    last_response_time_ms: float | None = None
    last_status_code: int | None = None
    last_error: str | None = None
    uptime_percentage: float = 100.0
    total_checks: int = 0
    successful_checks: int = 0
    ssl_info: SSLStatusInfo = Field(default_factory=SSLStatusInfo)
    created_at: str
    updated_at: str


class CheckResultResponse(BaseModel):
    monitor_id: str
    checked_at: str
    is_up: bool
    status_code: int | None = None
    response_time_ms: float | None = None
    error: str | None = None
    ssl_days_remaining: int | None = None
    ssl_valid: bool | None = None


class IncidentResponse(BaseModel):
    incident_id: str
    customer_id: str
    monitor_id: str
    monitor_name: str
    monitor_url: str
    monitor_type: MonitorType
    status: Literal["OPEN", "RESOLVED"]
    cause: str
    started_at: str
    resolved_at: str | None = None
    duration_seconds: int | None = None


class AlertLogResponse(BaseModel):
    alert_id: str
    customer_id: str
    monitor_id: str
    monitor_name: str
    alert_type: Literal["DOWN", "RECOVERY", "SSL_EXPIRY", "TEST"]
    recipient: str
    subject: str
    delivery_status: Literal["SENT", "FAILED", "SKIPPED"]
    message: str
    created_at: str


# ---------------------------------------------------------------------------
# Dashboard, Status Pages, Reports & Usage
# ---------------------------------------------------------------------------
class DashboardTrendPoint(BaseModel):
    timestamp: str
    label: str
    uptime_pct: float
    avg_response_ms: float
    checks_count: int


class DashboardSummaryResponse(BaseModel):
    total_websites: int
    total_apis: int
    total_monitors: int
    healthy_services: int
    down_services: int
    unknown_services: int
    average_response_time_ms: float
    overall_uptime_percentage: float
    open_incidents_count: int
    ssl_expiring_soon_count: int
    recent_incidents: list[IncidentResponse]
    recent_checks: list[dict[str, Any]]
    availability_trends: list[DashboardTrendPoint]


class PublicStatusMonitorItem(BaseModel):
    name: str
    monitor_type: MonitorType
    status: MonitorStatus
    uptime_percentage: float
    last_response_time_ms: float | None = None
    last_checked_at: str | None = None


class PublicStatusPageResponse(BaseModel):
    slug: str
    title: str
    description: str
    company_name: str
    overall_status: Literal["OPERATIONAL", "DEGRADED", "OUTAGE", "NO_MONITORS"]
    monitors: list[PublicStatusMonitorItem]
    recent_incidents: list[IncidentResponse]
    generated_at: str


class MonitorReportRow(BaseModel):
    monitor_id: str
    name: str
    monitor_type: MonitorType
    url: str
    uptime_percentage: float
    total_checks: int
    failed_checks: int
    avg_response_time_ms: float
    incidents_count: int
    downtime_seconds: int
    ssl_days_remaining: int | None = None


class ReliabilityReportResponse(BaseModel):
    period: Literal["daily", "weekly"]
    generated_at: str
    period_start: str
    period_end: str
    overall_uptime_percentage: float
    average_response_time_ms: float
    total_incidents: int
    total_downtime_seconds: int
    monitors: list[MonitorReportRow]
    daily_trends: list[DashboardTrendPoint]


class UsageInfoResponse(BaseModel):
    plan_name: str
    monitors_used: int
    monitors_limit: int
    check_interval_seconds: int
    pilot_customer_cap: int
    history_retention_days: int
    aws_region: str
    estimated_monthly_footprint: str
