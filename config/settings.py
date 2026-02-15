"""Application settings managed via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration for the Personal CFO application."""

    # Application
    app_name: str = "Personal CFO - LASI Division"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: str = "development"

    # Database
    database_url: str = "postgresql+asyncpg://localhost:5432/personal_cfo"
    database_echo: bool = False

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Security
    secret_key: str = "CHANGE-ME-IN-PRODUCTION"
    access_token_expire_minutes: int = 60
    algorithm: str = "HS256"

    # NetSuite Integration
    netsuite_account_id: str = ""
    netsuite_consumer_key: str = ""
    netsuite_consumer_secret: str = ""
    netsuite_token_id: str = ""
    netsuite_token_secret: str = ""
    netsuite_base_url: str = ""

    # Pandia Integration
    pandia_api_url: str = ""
    pandia_api_key: str = ""

    # LNS Configuration
    lns_charge_rate: float = 0.045  # 4.5% of gross revenue for current year

    # Email / Reports
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    report_recipients: str = ""  # comma-separated emails

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": False}


settings = Settings()
