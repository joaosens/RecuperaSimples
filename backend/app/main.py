"""Entrypoint FastAPI do RecuperaSimples XML com CORS e auto-seed no startup."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api.routes_audits import router as audits_router
from app.api.routes_auth import router as auth_router
from app.api.routes_exports import router as exports_router
from app.api.routes_ncm_tools import router as ncm_tools_router
from app.api.routes_payments import router as payments_router
from app.config import get_settings
from app.db import engine, init_db
from app.seed import seed_ncm_rules

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if not settings.MERCADOPAGO_WEBHOOK_SECRET.strip():
        logger.warning(
            "MERCADOPAGO_WEBHOOK_SECRET está vazio: backend iniciado para permitir o primeiro boot na VPS. "
            "Cadastre a URL do webhook no Mercado Pago, preencha MERCADOPAGO_WEBHOOK_SECRET e reinicie o container "
            "para habilitar a validação de assinatura."
        )
    init_db()
    with Session(engine) as session:
        seed_ncm_rules(session)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="Motor determinístico de recuperação de PIS/COFINS Monofásico e ICMS-ST (Simples Nacional Anexo I).",
        lifespan=lifespan,
    )

    origins = [origin.strip().rstrip("/") for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]
    frontend_url = settings.frontend_public_url.strip().rstrip("/")
    if frontend_url and frontend_url not in origins:
        origins.append(frontend_url)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )

    @app.get("/api/health")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth_router)
    app.include_router(payments_router)
    app.include_router(audits_router)
    app.include_router(exports_router)
    app.include_router(ncm_tools_router)
    return app


app = create_app()
