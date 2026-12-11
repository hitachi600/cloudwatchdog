"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings supporting both local development and AWS Lambda."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CloudWatchdog"
    app_env: Literal["local", "dev", "prod"] = "local"
    auth_mode: Literal["local", "cognito"] = "local"
    storage_backend: Literal["dynamodb", "dynamodb_local", "memory"] = "dynamodb_local"
    mail_backend: Literal["console", "smtp", "ses", "sns"] = "console"
    report_storage: Literal["local", "s3"] = "local"

    aws_region: str = "ap-south-1"
    dynamodb_table_name: str = "cloudwatchdog_main"
    dynamodb_endpoint_url: str | None = "http://localhost:8001"
    s3_reports_bucket: str = ""
    s3_frontend_bucket: str = ""
    local_reports_dir: str = "./local_data/reports"

    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""

    ses_sender_email: str = "alerts@cloudwatchdog.local"
    sns_topic_arn: str = ""
    smtp_host: str = "localhost"
    smtp_port: int = 1025

    local_jwt_secret: str = "dev-only-local-jwt-secret-change-in-prod-32bytes"
    jwt_expiry_minutes: int = 60 * 24
    encryption_key: str = ""
    ssm_encryption_key_param: str = ""

    max_monitors_per_customer: int = Field(default=2, ge=1, le=50)
    max_pilot_customers: int = Field(default=5, ge=1, le=1000)
    monitor_interval_seconds: int = Field(default=300, ge=60, le=3600)
    http_check_timeout_max_seconds: int = Field(default=10, ge=1, le=30)
    check_history_ttl_days: int = Field(default=30, ge=1, le=365)

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"
    allow_private_targets_in_test: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
