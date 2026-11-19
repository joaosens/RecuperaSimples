"""Configurações centralizadas da aplicação via Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SQLITE_URL = f"sqlite:///{(PROJECT_ROOT / 'backend' / 'recuperasimples.db').as_posix()}"
LOCAL_HOSTS = {"localhost", "127.0.0.1", ""}


def _extract_host(domain_or_url: str) -> str:
    raw = (domain_or_url or "").strip().lower()
    if "://" in raw:
        raw = raw.split("://", 1)[1]
    raw = raw.split("/", 1)[0]
    return raw.split(":", 1)[0]


def _build_origin_url(domain_or_url: str, default_host: str) -> str:
    raw = (domain_or_url or "").strip().rstrip("/")
    if not raw:
        raw = default_host
    lower = raw.lower()
    if lower.startswith("http://") or lower.startswith("https://"):
        return raw
    host = _extract_host(raw)
    scheme = "http" if host in {"localhost", "127.0.0.1"} else "https"
    return f"{scheme}://{raw}"


class Settings(BaseSettings):
    """Configurações runtime padronizadas do RecuperaSimples XML."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: ClassVar[str] = "RecuperaSimples XML API"

    DATABASE_URL: str = DEFAULT_SQLITE_URL
    APP_DOMAIN: str = "localhost:3000"
    API_DOMAIN: str = "localhost:8000"
    ACME_EMAIL: str = ""
    JWT_SECRET_KEY: str = "recuperasimples-prod-ready-hmac-sha256-secret-key-2026"
    JWT_EXPIRE_MINUTES: int = 10080
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    MERCADOPAGO_ACCESS_TOKEN: str = ""
    MERCADOPAGO_WEBHOOK_SECRET: str = ""
    UNLOCK_PRICE_CENTS: int = 100
    REFERENCE_COMPETENCY: str = "2026-11"
    MAX_ZIP_UNCOMPRESSED_MB: int = 200
    MAX_ZIP_FILES: int = 5000

    @property
    def public_api_url(self) -> str:
        """Return public API origin URL derived from API_DOMAIN."""
        return _build_origin_url(self.API_DOMAIN, "localhost:8000")

    @property
    def frontend_public_url(self) -> str:
        """Return public frontend origin URL derived from APP_DOMAIN."""
        return _build_origin_url(self.APP_DOMAIN, "localhost:3000")

    @property
    def is_production(self) -> bool:
        """Return True when running on a non-local domain or PostgreSQL database."""
        db_lower = self.DATABASE_URL.strip().lower()
        if db_lower.startswith(("postgres://", "postgresql://", "postgresql+")):
            return True
        if _extract_host(self.API_DOMAIN) not in LOCAL_HOSTS:
            return True
        if _extract_host(self.APP_DOMAIN) not in LOCAL_HOSTS:
            return True
        return False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
