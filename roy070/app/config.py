"""Central configuration and banking policy constants."""

from functools import lru_cache
from decimal import Decimal
from urllib.parse import urlsplit
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    debug: bool = False
    secret_key: str = "development-only-change-this-secret-key"
    database_url: str = "postgresql+psycopg://finn:finn_dev_only@localhost:5432/finn"
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174"
    frontend_url: str = "http://localhost:5174"
    firebase_project_id: str = ""
    firebase_service_account_json: str = ""
    # Public Firebase web API key (safe to ship; overridable via env).
    firebase_web_api_key: str = "AIzaSyCHwbIPP34hM8HE5eUwZGCBqlYuRfRkMBI"
    session_idle_timeout_minutes: int = 10
    session_absolute_timeout_hours: int = 8
    login_max_failed_attempts: int = 5
    login_lockout_minutes: int = 15
    operation_challenge_ttl_seconds: int = 180
    password_reset_ttl_minutes: int = 15
    operation_challenge_max_attempts: int = 3
    seed_admin_email: str = "admin@example.com"
    seed_alice_email: str = "alice@example.com"
    seed_bob_email: str = "bob@example.com"
    seed_admin_password: str = ""
    seed_customer_password: str = ""
    transfer_per_transaction_limit: Decimal = Decimal("20000.00")
    transfer_daily_limit: Decimal = Decimal("50000.00")
    transfer_email_verification_threshold: Decimal = Decimal("1000.00")
    currency: str = "CNY"
    ai_base_url: str = ""
    ai_model: str = ""
    ai_api_key: str = ""
    ai_timeout_seconds: int = 60
    ai_max_output_tokens: int = 700
    persona_api_key: str = ""
    persona_template_id: str = ""
    persona_webhook_secret: str = ""
    persona_api_version: str = "2025-10-27"

    @field_validator("database_url")
    @classmethod
    def require_database_url(cls, value: str) -> str:
        if not value.startswith(("postgresql://", "postgresql+psycopg://")):
            raise ValueError("FINN requires PostgreSQL. DATABASE_URL must use PostgreSQL.")
        return value

    @field_validator("ai_base_url")
    @classmethod
    def validate_ai_endpoint(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if not value:
            return ""
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("AI_BASE_URL must be an HTTP or HTTPS base URL")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("AI_BASE_URL cannot contain credentials, query parameters or fragments")
        local_hosts = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
        if parsed.scheme == "http" and parsed.hostname not in local_hosts:
            raise ValueError("AI_BASE_URL must use HTTPS unless it points to a local model server.")
        return value

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        value = value.upper().strip()
        if len(value) != 3 or not value.isalpha():
            raise ValueError("CURRENCY must be a three-letter ISO currency code")
        return value

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.app_env.lower() == "production":
            if (
                len(self.secret_key) < 32
                or self.secret_key.startswith(("development-", "replace-with-"))
            ):
                raise ValueError("Production SECRET_KEY must be a random value of at least 32 characters")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if "finn_dev_only" in self.database_url:
                raise ValueError("Change the development PostgreSQL password in production")
            if not self.firebase_project_id.strip():
                raise ValueError("FIREBASE_PROJECT_ID is required in production")
            if not self.frontend_url.startswith("https://"):
                raise ValueError("FRONTEND_URL must use HTTPS in production")
            origins = self.cors_origin_list
            if not origins or any(not origin.startswith("https://") for origin in origins):
                raise ValueError("Production CORS_ORIGINS must contain only explicit HTTPS origins")
            if "*" in origins or any("localhost" in origin or "127.0.0.1" in origin for origin in origins):
                raise ValueError("Production CORS_ORIGINS cannot contain wildcards or local development origins")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
