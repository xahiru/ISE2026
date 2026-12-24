import pytest
from pydantic import ValidationError
from app.config import Settings


def test_sqlite_database_url_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="sqlite:///./finn.db")


def test_postgresql_driver_is_accepted():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://finn:password@localhost:5432/finn",
    )
    assert settings.database_url.startswith("postgresql+psycopg://")


def test_production_rejects_development_secret():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="development-only-change-this-secret-key",
            database_url="postgresql+psycopg://finn:password@localhost:5432/finn",
        )


def test_production_requires_firebase_and_https_frontend():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="a-random-production-secret-with-more-than-thirty-two-characters",
            database_url="postgresql+psycopg://finn:secure-password@db.example.com:5432/finn",
            firebase_project_id="finn-production",
            frontend_url="http://app.example.com",
            cors_origins="https://app.example.com",
        )


def test_production_rejects_http_cors_origin():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="a-random-production-secret-with-more-than-thirty-two-characters",
            database_url="postgresql+psycopg://finn:secure-password@db.example.com:5432/finn",
            firebase_project_id="finn-production",
            frontend_url="https://app.example.com",
            cors_origins="https://app.example.com,http://localhost:5174",
        )


def test_production_rejects_example_secret():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            secret_key="replace-with-at-least-32-random-bytes",
            database_url="postgresql+psycopg://finn:secure-password@db.example.com:5432/finn",
            firebase_project_id="finn-production",
            frontend_url="https://app.example.com",
            cors_origins="https://app.example.com",
        )


def test_local_ai_endpoint_defaults_to_disabled():
    settings = Settings(_env_file=None)
    assert settings.ai_base_url == ""
    assert settings.ai_model == ""


def test_local_ai_endpoint_accepts_lm_studio():
    settings = Settings(
        _env_file=None,
        ai_base_url="http://127.0.0.1:1234/v1",
        ai_model="local-model-id",
    )
    assert settings.ai_base_url == "http://127.0.0.1:1234/v1"
    assert settings.ai_model == "local-model-id"


def test_ai_endpoint_accepts_https_remote_provider():
    settings = Settings(
        _env_file=None,
        ai_base_url="https://integrate.api.nvidia.com/v1",
        ai_model="nvidia/nemotron-3.5-lightning-30b-a3b",
    )
    assert settings.ai_base_url == "https://integrate.api.nvidia.com/v1"
    assert settings.ai_model == "nvidia/nemotron-3.5-lightning-30b-a3b"


def test_ai_endpoint_rejects_plain_http_remote_provider():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ai_base_url="http://api.example.com/v1",
            ai_model="hosted-model",
        )


def test_local_ai_endpoint_rejects_embedded_credentials():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ai_base_url="http://user:password@127.0.0.1:1234/v1",
            ai_model="local-model-id",
        )
