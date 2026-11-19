"""Autenticação JWT multi-tenant, gestão de escritório contábil e Visão Geral da Carteira."""

from __future__ import annotations

import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.auth import (
    create_access_token,
    ensure_demo_tenant_and_user,
    get_current_tenant_and_user,
    hash_password,
    verify_password,
)
from app.config import get_settings
from app.db import get_session
from app.models.entities import AccountingTenant, AuditCase, TenantUser
from app.schemas.api import (
    AuthLoginRequest,
    AuthMeResponse,
    AuthRegisterRequest,
    AuthSessionResponse,
    TenantBrandingRequest,
    TenantPortfolioClientRow,
    TenantPortfolioKpis,
    TenantPortfolioResponse,
    TenantSummaryOut,
    TenantUserOut,
)
from app.seed import run_seed
from app.services_audit import is_audit_paid, normalize_cnpj

router = APIRouter(tags=["auth-tenant"])


def _slugify(name: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    base = clean[:40] or "escritorio"
    return f"{base}-{secrets.token_hex(3)}"


def _to_tenant_out(tenant: AccountingTenant) -> TenantSummaryOut:
    return TenantSummaryOut(
        id=tenant.id or 0,
        slug=tenant.slug,
        firm_name=tenant.firm_name,
        firm_cnpj=tenant.firm_cnpj,
        plan_status=tenant.plan_status,
        created_at=tenant.created_at,
    )


def _to_user_out(user: TenantUser) -> TenantUserOut:
    return TenantUserOut(
        id=user.id or 0,
        tenant_id=user.tenant_id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
    )


@router.post(
    "/api/auth/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_tenant(
    payload: AuthRegisterRequest,
    session: Session = Depends(get_session),
) -> AuthSessionResponse:
    """Create a new AccountingTenant + admin TenantUser and issue a JWT token."""
    clean_email = payload.email.strip().lower()
    if "@" not in clean_email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe um e-mail válido.",
        )

    existing = session.exec(select(TenantUser).where(TenantUser.email == clean_email)).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail.",
        )

    firm_name = payload.firm_name.strip()
    if not firm_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Razão social do escritório é obrigatória.",
        )
    full_name = (payload.full_name or "").strip() or firm_name

    raw_cnpj = ((payload.cnpj if payload.cnpj is not None else payload.firm_cnpj) or "").strip()
    if raw_cnpj:
        try:
            clean_cnpj = normalize_cnpj(raw_cnpj)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
    else:
        clean_cnpj = ""

    tenant = AccountingTenant(
        slug=_slugify(firm_name),
        firm_name=firm_name,
        firm_cnpj=clean_cnpj,
        plan_status="TRIAL",
    )
    session.add(tenant)
    session.flush()

    user = TenantUser(
        tenant_id=tenant.id,  # type: ignore[arg-type]
        email=clean_email,
        full_name=full_name,
        password_hash=hash_password(payload.password),
        role="ADMIN",
    )
    session.add(user)
    session.commit()
    session.refresh(tenant)
    session.refresh(user)

    token = create_access_token(
        user_id=user.id or 0,
        tenant_id=tenant.id or 0,
        email=user.email,
    )
    return AuthSessionResponse(
        access_token=token,
        user=_to_user_out(user),
        tenant=_to_tenant_out(tenant),
    )


@router.post("/api/auth/login", response_model=AuthSessionResponse)
def login_tenant(
    payload: AuthLoginRequest,
    session: Session = Depends(get_session),
) -> AuthSessionResponse:
    """Authenticate an existing accounting firm user and issue HS256 JWT."""
    clean_email = payload.email.strip().lower()
    user = session.exec(select(TenantUser).where(TenantUser.email == clean_email)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
        )

    tenant = session.get(AccountingTenant, user.tenant_id)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant vinculado ao usuário não encontrado.",
        )

    token = create_access_token(
        user_id=user.id or 0,
        tenant_id=tenant.id or 0,
        email=user.email,
    )
    return AuthSessionResponse(
        access_token=token,
        user=_to_user_out(user),
        tenant=_to_tenant_out(tenant),
    )


@router.post("/api/auth/demo-login", response_model=AuthSessionResponse)
def demo_login(session: Session = Depends(get_session)) -> AuthSessionResponse:
    """1-click login with pre-populated Demo Accounting Firm account."""
    settings = get_settings()
    if settings.ENV.strip().lower() in {"production", "prod"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Login de demonstração desabilitado em produção.",
        )

    run_seed(session, force_demo_audits=False)
    tenant, user = ensure_demo_tenant_and_user(session)
    token = create_access_token(
        user_id=user.id or 0,
        tenant_id=tenant.id or 0,
        email=user.email,
    )
    return AuthSessionResponse(
        access_token=token,
        user=_to_user_out(user),
        tenant=_to_tenant_out(tenant),
    )


@router.get("/api/auth/me", response_model=AuthMeResponse)
def get_me(
    auth_ctx: tuple[AccountingTenant, TenantUser] = Depends(get_current_tenant_and_user),
) -> AuthMeResponse:
    """Return authenticated user and accounting firm tenant context."""
    tenant, user = auth_ctx
    return AuthMeResponse(user=_to_user_out(user), tenant=_to_tenant_out(tenant))


@router.put("/api/tenant/branding", response_model=TenantSummaryOut)
def update_tenant_branding(
    payload: TenantBrandingRequest,
    auth_ctx: tuple[AccountingTenant, TenantUser] = Depends(get_current_tenant_and_user),
    session: Session = Depends(get_session),
) -> TenantSummaryOut:
    """Update accounting firm name & CNPJ used as default White-Label PDF header."""
    tenant, _ = auth_ctx
    clean_name = payload.firm_name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Nome do escritório contábil é obrigatório.",
        )
    try:
        clean_cnpj = normalize_cnpj(payload.firm_cnpj)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    tenant.firm_name = clean_name
    tenant.firm_cnpj = clean_cnpj
    session.add(tenant)
    session.commit()
    session.refresh(tenant)
    return _to_tenant_out(tenant)


@router.get("/api/tenant/portfolio", response_model=TenantPortfolioResponse)
def get_tenant_portfolio(
    auth_ctx: tuple[AccountingTenant, TenantUser] = Depends(get_current_tenant_and_user),
    session: Session = Depends(get_session),
) -> TenantPortfolioResponse:
    """Consolidated 'Visão Geral da Carteira Contábil' strictly scoped to tenant_id."""
    tenant, _ = auth_ctx
    audits = list(
        session.exec(
            select(AuditCase)
            .where(AuditCase.tenant_id == tenant.id)
            .order_by(AuditCase.created_at.desc(), AuditCase.id.desc())
        ).all()
    )

    clients_map: dict[str, TenantPortfolioClientRow] = {}
    paid_count = 0
    pending_count = 0
    total_rev = 0
    total_rec = 0

    for audit in audits:
        paid = is_audit_paid(audit, tenant)
        eff_status = "PAID" if paid else audit.payment_status
        if paid:
            paid_count += 1
        else:
            pending_count += 1
        total_rev += audit.total_commercial_revenue_cents
        total_rec += audit.total_recoverable_cents

        existing = clients_map.get(audit.cnpj)
        if existing is None:
            clients_map[audit.cnpj] = TenantPortfolioClientRow(
                cnpj=audit.cnpj,
                company_name=audit.company_name,
                audits_count=1,
                latest_public_token=audit.public_token,
                latest_competency=audit.created_at.strftime("%Y-%m"),
                total_commercial_revenue_cents=audit.total_commercial_revenue_cents,
                total_recoverable_cents=audit.total_recoverable_cents,
                monthly_status=eff_status,
                updated_at=audit.created_at,
            )
        else:
            existing.audits_count += 1
            existing.total_commercial_revenue_cents += audit.total_commercial_revenue_cents
            existing.total_recoverable_cents += audit.total_recoverable_cents

    return TenantPortfolioResponse(
        tenant=_to_tenant_out(tenant),
        kpis=TenantPortfolioKpis(
            total_cnpjs=len(clients_map),
            total_audits=len(audits),
            paid_audits=paid_count,
            pending_audits=pending_count,
            total_audited_revenue_cents=total_rev,
            total_recoverable_cents=total_rec,
        ),
        clients=list(clients_map.values()),
    )
