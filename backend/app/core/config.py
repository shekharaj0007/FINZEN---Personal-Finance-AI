"""
Central application settings, loaded from environment variables.
Mirrors the config every service in the architecture diagram depends on.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    APP_NAME: str = "FinZen API"
    ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # Database — SQLite for local dev (no Docker); PostgreSQL for production
    DATABASE_URL: str = "sqlite:///./finzen.db"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Account Aggregator — Setu sandbox (https://docs.setu.co/data/account-aggregator)
    SETU_BASE_URL: str = "https://fiu-sandbox.setu.co"
    SETU_CLIENT_ID: str = ""
    SETU_CLIENT_SECRET: str = ""
    SETU_PRODUCT_INSTANCE_ID: str = ""
    FIU_ID: str = ""  # your FIU's registered id on the AA network, from the Bridge
    AA_REDIRECT_URL: str = "http://localhost:3000/aa/callback"
    AA_NOTIFICATION_SHARED_SECRET: str = ""  # used to verify webhook authenticity

    # LLM Advisory layer
    ANTHROPIC_API_KEY: str = ""
    ADVISOR_MODEL: str = "claude-sonnet-4-6"

    # Multi-tenancy
    DEFAULT_TENANT: str = "finzen-consumer"


@lru_cache
def get_settings() -> Settings:
    return Settings()
