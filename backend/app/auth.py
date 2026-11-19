"""JWT HS256 stdlib authentication, PBKDF2-SHA256 password hashing, and multi-tenant isolation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session, select

from app.config import get_settings
from app.db import get_session
from app.models.entities import AccountingTenant, AuditCase, TenantUser

DEMO_TENANT_SLUG = "demo-contabilidade"
DEMO_FIRM_NAME = "Vanguarda Contabilidade Consultiva Ltda"
DEMO_FIRM_CNPJ = "11222333000181"
DEMO_USER_EMAIL = "contador@vanguardacontabil.com.br"
DEMO_USER_NAME = "Dra. Helena Martins (Contadora Parceira)"
DEMO_USER_PASSWORD = "Demo@2026!"
PBKDF2_ITERATIONS = 210_000


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password against stored PBKDF2-HMAC-SHA256 digest in constant time."""
    try:
        scheme, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except ValueError:
        return False
    computed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(computed, expected_hex)


def create_access_token(
    *,
    user_id: int,
    tenant_id: int,
    email: str,
    expires_minutes: int | None = None,
) -> str:
    """Create a signed RFC 7519 HS256 JWT token using Python stdlib hmac/sha256."""
    settings = get_settings()
    exp_mins = expires_minutes if expires_minutes is not None else settings.JWT_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    exp_dt = now + timedelta(minutes=exp_mins)

    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "tenant_id": tenant_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int(exp_dt.timestamp()),
    }

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate HS256 JWT signature and expiration timestamp."""
    settings = get_settings()
    parts = (token or "").split(".")
    if len(parts) != 3:
        raise ValueError("Token JWT malformado.")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    try:
        actual_sig = _b64url_decode(sig_b64)
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise ValueError("Falha ao decodificar token JWT.") from exc

    if header.get("alg") != "HS256":
        raise ValueError("Algoritmo JWT não suportado.")
    if not hmac.compare_digest(actual_sig, expected_sig):
        raise ValueError("Assinatura JWT inválida.")

    exp = payload.get("exp")
    if not isinstance(exp, int) or int(datetime.now(timezone.utc).timestamp()) >= exp:
        raise ValueError("Token JWT expirado.")

    return payload


def _extract_bearer_token(authorization: Optional[str]) -> str:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cabeçalho Authorization Bearer ausente.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Formato Authorization inválido. Utilize Bearer <token>.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return parts[1].strip()


def ensure_demo_tenant_and_user(session: Session) -> tuple[AccountingTenant, TenantUser]:
    """Ensure the seeded demo accounting tenant and partner user exist and own orphan seed rows."""
    tenant = session.exec(
        select(AccountingTenant).where(AccountingTenant.slug == DEMO_TENANT_SLUG)
    ).first()
    if tenant is None:
        tenant = AccountingTenant(
            slug=DEMO_TENANT_SLUG,
            firm_name=DEMO_FIRM_NAME,
            firm_cnpj=DEMO_FIRM_CNPJ,
            plan_status="TRIAL",
        )
        session.add(tenant)
        session.commit()
        session.refresh(tenant)

    user = session.exec(
        select(TenantUser).where(TenantUser.email == DEMO_USER_EMAIL)
    ).first()
    if user is None:
        user = TenantUser(
            tenant_id=tenant.id,  # type: ignore[arg-type]
            email=DEMO_USER_EMAIL,
            full_name=DEMO_USER_NAME,
            password_hash=hash_password(DEMO_USER_PASSWORD),
            role="PARTNER",
        )
        session.add(user)
        session.commit()
        session.refresh(user)

    # Associate any tenantless seed/legacy rows to the demo tenant
    orphan_audits = list(session.exec(select(AuditCase).where(AuditCase.tenant_id == None)).all())  # noqa: E711
    if orphan_audits:
        for audit in orphan_audits:
            audit.tenant_id = tenant.id
            if audit.is_unlocked and audit.payment_status != "PAID":
                audit.payment_status = "PAID"
            session.add(audit)
        session.commit()

    return tenant, user


def _resolve_token_entities(session: Session, token: str) -> tuple[AccountingTenant, TenantUser]:
    try:
        payload = decode_access_token(token)
        user_id = int(str(payload.get("sub", "")))
        tenant_id = int(payload.get("tenant_id", 0))
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Sessão inválida ou expirada: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = session.get(TenantUser, user_id)
    tenant = session.get(AccountingTenant, tenant_id)
    if user is None or tenant is None or user.tenant_id != tenant.id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais do token não correspondem a um tenant ativo.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return tenant, user


def get_current_tenant_and_user(
    authorization: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
) -> tuple[AccountingTenant, TenantUser]:
    """Strict auth dependency: requires valid Bearer JWT (HTTP 401 otherwise)."""
    token = _extract_bearer_token(authorization)
    return _resolve_token_entities(session, token)


def get_optional_tenant(
    authorization: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
) -> AccountingTenant:
    """Hybrid auth dependency: validates Bearer JWT if sent, or falls back to Demo tenant."""
    if authorization:
        token = _extract_bearer_token(authorization)
        tenant, _ = _resolve_token_entities(session, token)
        return tenant
    tenant, _ = ensure_demo_tenant_and_user(session)
    return tenant


def get_optional_auth_tenant(
    authorization: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
) -> Optional[AccountingTenant]:
    """Return authenticated tenant when Authorization header is sent, else None."""
    if not authorization:
        return None
    token = _extract_bearer_token(authorization)
    tenant, _ = _resolve_token_entities(session, token)
    return tenant
