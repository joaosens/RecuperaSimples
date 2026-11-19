"""Configurações centralizadas da aplicação via Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SQLITE_URL = f"sqlite:///{(PROJECT_ROOT / 'backend' / 'recuperasimples.db').as_posix()}"


class Settings(BaseSettings):
    """Configurações runtime do RecuperaSimples XML."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "RecuperaSimples XML API"
    ENV: str = "development"
    DATABASE_URL: str = DEFAULT_SQLITE_URL
    MAX_ZIP_UNCOMPRESSED_MB: int = 200
    MAX_ZIP_FILES: int = 5000
    UNLOCK_PRICE_CENTS: int = 29700
    REFERENCE_COMPETENCY: str = "2026-11"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    JWT_SECRET_KEY: str = "recuperasimples-prod-ready-hmac-sha256-secret-key-2026"
    JWT_EXPIRE_MINUTES: int = 10080
    PAYMENT_WEBHOOK_SECRET: str = "whsec_dev_sim_secret_2026"
    MERCADOPAGO_ACCESS_TOKEN: str = ""
    MERCADOPAGO_WEBHOOK_SECRET: str = ""
    PUBLIC_API_URL: str = "http://localhost:8000"
    FRONTEND_PUBLIC_URL: str = "http://localhost:3000"

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.ENV.strip().lower() in {"production", "prod"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
