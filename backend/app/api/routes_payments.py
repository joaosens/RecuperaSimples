"""Checkout Pix Mercado Pago, Webhook com verificação server-to-server, Simulação Dev e White-Label."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlmodel import Session, select

from app.auth import get_optional_auth_tenant
from app.config import get_settings
from app.db import get_session
from app.models.entities import AccountingTenant, AuditCase
from app.schemas.api import (
    CheckoutCardRequest,
    CheckoutCardResponse,
    CheckoutPixRequest,
    CheckoutPixResponse,
    UnlockAuditResponse,
    WebhookAckResponse,
    WhiteLabelUpdateRequest,
)
from app.services_audit import is_audit_paid, normalize_cnpj

router = APIRouter(tags=["payments"])

MERCADOPAGO_PAYMENTS_URL = "https://api.mercadopago.com/v1/payments"
MERCADOPAGO_PREFERENCES_URL = "https://api.mercadopago.com/checkout/preferences"
DEFAULT_DEV_WEBHOOK_SECRET = "whsec_dev_sim_secret_2026"


def _verify_cross_tenant(audit_case: AuditCase, auth_tenant: Optional[AccountingTenant]) -> None:
    if (
        auth_tenant is not None
        and audit_case.tenant_id is not None
        and audit_case.tenant_id != auth_tenant.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: esta auditoria pertence a outro escritório contábil.",
        )


def _mark_audit_paid(
    session: Session,
    audit_case: AuditCase,
    *,
    provider: str,
    channel: str,
    charge_id: str | None = None,
) -> None:
    audit_case.is_unlocked = True
    audit_case.payment_status = "PAID"
    audit_case.payment_provider = provider
    if charge_id:
        audit_case.external_charge_id = charge_id
    audit_case.unlock_channel = channel
    if audit_case.unlocked_at is None:
        audit_case.unlocked_at = datetime.now(timezone.utc)
    session.add(audit_case)
    session.commit()
    session.refresh(audit_case)


def _generate_pix_emv(charge_id: str, amount_cents: int, firm_name: str) -> str:
    reais = f"{amount_cents // 100}.{amount_cents % 100:02d}"
    merchant = (firm_name or "RECUPERASIMPLES")[:20].upper()
    return (
        f"00020126580014BR.GOV.BCB.PIX0136{charge_id}"
        f"5204000053039865406{reais}5802BR5913{merchant}6009SAO PAULO6304ABCD"
    )


def _build_mp_payment_json(
    *,
    amount_cents: int,
    payer_email: str,
    external_reference: str,
    description: str,
    notification_url: str | None,
) -> bytes:
    """Serialize Mercado Pago Pix payment payload using Decimal without float."""
    amount_dec = (Decimal(amount_cents) / Decimal(100)).quantize(Decimal("0.01"))
    amount_literal = format(amount_dec, "f")
    body: dict[str, Any] = {
        "payment_method_id": "pix",
        "description": description,
        "external_reference": external_reference,
        "payer": {"email": payer_email},
    }
    if notification_url:
        body["notification_url"] = notification_url
    rest_json = json.dumps(body, ensure_ascii=False)
    raw = '{"transaction_amount": ' + amount_literal + ", " + rest_json[1:]
    return raw.encode("utf-8")


def _build_mp_preference_json(
    *,
    amount_cents: int,
    title: str,
    payer_email: str,
    external_reference: str,
    back_url: str,
    include_auto_return: bool,
    notification_url: str | None,
) -> bytes:
    """Serialize Mercado Pago Checkout Pro preference payload using Decimal without float."""
    amount_dec = (Decimal(amount_cents) / Decimal(100)).quantize(Decimal("0.01"))
    amount_literal = format(amount_dec, "f")

    item_rest = json.dumps(
        {
            "title": title,
            "quantity": 1,
            "currency_id": "BRL",
        },
        ensure_ascii=False,
    )
    item_raw = '{"unit_price": ' + amount_literal + ", " + item_rest[1:]

    outer_body: dict[str, Any] = {
        "external_reference": external_reference,
        "payer": {"email": payer_email},
        "back_urls": {
            "success": back_url,
            "failure": back_url,
            "pending": back_url,
        },
        "payment_methods": {
            "installments": 12,
        },
    }
    if include_auto_return:
        outer_body["auto_return"] = "approved"
    if notification_url:
        outer_body["notification_url"] = notification_url

    outer_rest = json.dumps(outer_body, ensure_ascii=False)
    raw = '{"items": [' + item_raw + "], " + outer_rest[1:]
    return raw.encode("utf-8")


def _verify_mp_webhook_auth(
    *,
    secret: str,
    query_token: Optional[str],
    x_signature: Optional[str],
    x_request_id: Optional[str],
    data_id: str,
) -> bool:
    """Verify Mercado Pago webhook token or HMAC-SHA256 x-signature in constant time."""
    if not secret:
        return False
    if query_token and hmac.compare_digest(query_token, secret):
        return True
    if x_signature and hmac.compare_digest(x_signature, secret):
        return True
    if x_signature:
        ts_val = ""
        v1_val = ""
        for part in x_signature.split(","):
            kv = part.strip().split("=", 1)
            if len(kv) != 2:
                continue
            key, val = kv[0].strip(), kv[1].strip()
            if key == "ts":
                ts_val = val
            elif key == "v1":
                v1_val = val
        if ts_val and v1_val:
            manifest_parts: list[str] = []
            if data_id:
                manifest_parts.append(f"id:{data_id.lower()};")
            if x_request_id:
                manifest_parts.append(f"request-id:{x_request_id};")
            manifest_parts.append(f"ts:{ts_val};")
            manifest = "".join(manifest_parts)
            expected = hmac.new(
                secret.encode("utf-8"),
                manifest.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            if hmac.compare_digest(v1_val.lower(), expected.lower()):
                return True
    return False


@router.post("/api/public/audits/{public_token}/checkout", response_model=CheckoutPixResponse)
async def create_pix_checkout(
    public_token: str,
    payload: Optional[CheckoutPixRequest] = None,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> CheckoutPixResponse:
    """Create a Pix charge via Mercado Pago (or dev fallback) putting audit in PENDING_PIX."""
    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada.")
    _verify_cross_tenant(audit_case, auth_tenant)

    req = payload or CheckoutPixRequest()
    tenant = (
        session.get(AccountingTenant, audit_case.tenant_id)
        if audit_case.tenant_id is not None
        else None
    )
    if is_audit_paid(audit_case, tenant):
        return CheckoutPixResponse(
            public_token=audit_case.public_token,
            payment_status="PAID",
            payment_provider=audit_case.payment_provider or "MERCADOPAGO",
            external_charge_id=audit_case.external_charge_id or f"paid_{audit_case.public_token}",
            amount_cents=audit_case.unlock_price_cents,
            pix_copy_paste=audit_case.pix_copy_paste or "",
            pix_qr_base64=audit_case.pix_qr_base64,
        )

    settings = get_settings()
    mp_token = settings.MERCADOPAGO_ACCESS_TOKEN.strip()
    is_prod = settings.is_production

    if mp_token:
        amount_cents = (
            audit_case.unlock_price_cents
            if audit_case.unlock_price_cents > 0
            else settings.UNLOCK_PRICE_CENTS
        )
        attempt = (audit_case.checkout_attempts or 0) + 1
        idempotency_key = f"{audit_case.public_token}-{attempt}"
        payer_email = (req.payer_email or "").strip() or "cliente@recuperasimples.com.br"

        notification_url: str | None = None
        public_api_url = settings.PUBLIC_API_URL.strip()
        if public_api_url.lower().startswith("https://"):
            base_api = public_api_url.rstrip("/")
            wh_secret = settings.MERCADOPAGO_WEBHOOK_SECRET.strip()
            notification_url = (
                f"{base_api}/api/payments/webhook?token={wh_secret}"
                if wh_secret
                else f"{base_api}/api/payments/webhook"
            )

        payload_bytes = _build_mp_payment_json(
            amount_cents=amount_cents,
            payer_email=payer_email,
            external_reference=audit_case.public_token,
            description=f"RecuperaSimples XML - Dossie {audit_case.company_name}"[:250],
            notification_url=notification_url,
        )

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    MERCADOPAGO_PAYMENTS_URL,
                    headers={
                        "Authorization": f"Bearer {mp_token}",
                        "X-Idempotency-Key": idempotency_key,
                        "Content-Type": "application/json",
                    },
                    content=payload_bytes,
                )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Falha de comunicação ao gerar cobrança Pix no Mercado Pago.",
            ) from exc

        if resp.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Mercado Pago recusou a criação do pagamento Pix (HTTP {resp.status_code}).",
            )

        try:
            mp_data = resp.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Resposta inválida do Mercado Pago ao criar pagamento Pix.",
            ) from exc

        charge_id = str(mp_data.get("id") or "").strip() if isinstance(mp_data, dict) else ""
        poi = mp_data.get("point_of_interaction") if isinstance(mp_data, dict) else None
        tx_data = poi.get("transaction_data") if isinstance(poi, dict) else None
        pix_code = str(tx_data.get("qr_code") or "").strip() if isinstance(tx_data, dict) else ""
        pix_qr_base64 = (
            str(tx_data.get("qr_code_base64") or "").strip() or None
            if isinstance(tx_data, dict)
            else None
        )

        if not charge_id or not pix_code:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Mercado Pago não retornou ID ou QR Code Pix válido.",
            )

        audit_case.checkout_attempts = attempt
        audit_case.payment_status = "PENDING_PIX"
        audit_case.payment_provider = "MERCADOPAGO"
        audit_case.external_charge_id = charge_id
        audit_case.pix_copy_paste = pix_code
        audit_case.pix_qr_base64 = pix_qr_base64
        session.add(audit_case)
        session.commit()
        session.refresh(audit_case)

        return CheckoutPixResponse(
            public_token=audit_case.public_token,
            payment_status=audit_case.payment_status,
            payment_provider="MERCADOPAGO",
            external_charge_id=charge_id,
            amount_cents=amount_cents,
            pix_copy_paste=pix_code,
            pix_qr_base64=pix_qr_base64,
        )

    if is_prod:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gateway Pix Mercado Pago não configurado em produção (MERCADOPAGO_ACCESS_TOKEN ausente).",
        )

    provider = req.provider.strip().upper() if req.provider and req.provider.strip() else "ASAAS"
    if provider not in {"MERCADOPAGO", "ASAAS", "STRIPE"}:
        provider = "ASAAS"

    charge_id = audit_case.external_charge_id or f"pay_{provider.lower()}_{secrets.token_hex(6)}"
    pix_code = audit_case.pix_copy_paste or _generate_pix_emv(
        charge_id,
        audit_case.unlock_price_cents,
        tenant.firm_name if tenant else "RECUPERASIMPLES",
    )

    audit_case.payment_status = "PENDING_PIX"
    audit_case.payment_provider = provider
    audit_case.external_charge_id = charge_id
    audit_case.pix_copy_paste = pix_code
    session.add(audit_case)
    session.commit()
    session.refresh(audit_case)

    return CheckoutPixResponse(
        public_token=audit_case.public_token,
        payment_status=audit_case.payment_status,
        payment_provider=provider,
        external_charge_id=charge_id,
        amount_cents=audit_case.unlock_price_cents,
        pix_copy_paste=pix_code,
        pix_qr_base64=audit_case.pix_qr_base64,
    )


@router.post("/api/public/audits/{public_token}/checkout-card", response_model=CheckoutCardResponse)
async def create_card_checkout(
    public_token: str,
    payload: Optional[CheckoutCardRequest] = None,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> CheckoutCardResponse:
    """Create a Mercado Pago Checkout Pro preference for Credit Card payments (up to 12x)."""
    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada.")
    _verify_cross_tenant(audit_case, auth_tenant)

    settings = get_settings()
    frontend_base = settings.FRONTEND_PUBLIC_URL.strip().rstrip("/") or "http://localhost:3000"
    audit_url = f"{frontend_base}/audits/{audit_case.public_token}"

    req = payload or CheckoutCardRequest()
    tenant = (
        session.get(AccountingTenant, audit_case.tenant_id)
        if audit_case.tenant_id is not None
        else None
    )
    amount_cents = (
        audit_case.unlock_price_cents
        if audit_case.unlock_price_cents > 0
        else settings.UNLOCK_PRICE_CENTS
    )

    if is_audit_paid(audit_case, tenant):
        return CheckoutCardResponse(
            public_token=audit_case.public_token,
            payment_status="PAID",
            payment_provider=audit_case.payment_provider or "MERCADOPAGO",
            preference_id=audit_case.external_charge_id or f"paid_{audit_case.public_token}",
            amount_cents=amount_cents,
            checkout_url=audit_url,
        )

    mp_token = settings.MERCADOPAGO_ACCESS_TOKEN.strip()
    if not mp_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Checkout de Cartão de Crédito indisponível: MERCADOPAGO_ACCESS_TOKEN não configurado.",
        )

    payer_email = (req.payer_email or "").strip() or "cliente@recuperasimples.com.br"
    notification_url: str | None = None
    public_api_url = settings.PUBLIC_API_URL.strip()
    if public_api_url.lower().startswith("https://"):
        base_api = public_api_url.rstrip("/")
        wh_secret = settings.MERCADOPAGO_WEBHOOK_SECRET.strip()
        notification_url = (
            f"{base_api}/api/payments/webhook?token={wh_secret}"
            if wh_secret
            else f"{base_api}/api/payments/webhook"
        )

    payload_bytes = _build_mp_preference_json(
        amount_cents=amount_cents,
        title=f"Dossiê RecuperaSimples XML - {audit_case.company_name}"[:250],
        payer_email=payer_email,
        external_reference=audit_case.public_token,
        back_url=audit_url,
        include_auto_return=frontend_base.lower().startswith("https://"),
        notification_url=notification_url,
    )

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                MERCADOPAGO_PREFERENCES_URL,
                headers={
                    "Authorization": f"Bearer {mp_token}",
                    "Content-Type": "application/json",
                },
                content=payload_bytes,
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Falha de comunicação ao gerar checkout de cartão no Mercado Pago.",
        ) from exc

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Mercado Pago recusou a criação da preferência de cartão (HTTP {resp.status_code}).",
        )

    try:
        mp_data = resp.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Resposta inválida do Mercado Pago ao criar preferência de cartão.",
        ) from exc

    preference_id = str(mp_data.get("id") or "").strip() if isinstance(mp_data, dict) else ""
    checkout_url = (
        str(mp_data.get("init_point") or mp_data.get("sandbox_init_point") or "").strip()
        if isinstance(mp_data, dict)
        else ""
    )
    if not preference_id or not checkout_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Mercado Pago não retornou preferência ou URL de checkout válida.",
        )

    if audit_case.payment_status == "LOCKED":
        audit_case.payment_status = "PENDING_CARD"
    audit_case.payment_provider = "MERCADOPAGO"
    if not audit_case.external_charge_id:
        audit_case.external_charge_id = preference_id
    session.add(audit_case)
    session.commit()
    session.refresh(audit_case)

    return CheckoutCardResponse(
        public_token=audit_case.public_token,
        payment_status=audit_case.payment_status,
        payment_provider="MERCADOPAGO",
        preference_id=preference_id,
        amount_cents=amount_cents,
        checkout_url=checkout_url,
    )


@router.post("/api/public/audits/{public_token}/simulate-pix", response_model=UnlockAuditResponse)
def simulate_pix_confirmation(
    public_token: str,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> UnlockAuditResponse:
    """Dev-only 1-click button endpoint simulating instant Pix webhook confirmation."""
    settings = get_settings()
    if settings.is_production:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Simulação de Pix desabilitada em produção.",
        )

    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada.")
    _verify_cross_tenant(audit_case, auth_tenant)

    charge_id = audit_case.external_charge_id or f"pix_sim_{secrets.token_hex(5)}"
    _mark_audit_paid(
        session,
        audit_case,
        provider="ASAAS_PIX_SIM",
        channel="DEV_SIMULATE_PIX",
        charge_id=charge_id,
    )
    return UnlockAuditResponse(
        public_token=audit_case.public_token,
        is_unlocked=True,
        payment_status="PAID",
        unlock_channel=audit_case.unlock_channel or "DEV_SIMULATE_PIX",
        unlocked_at=audit_case.unlocked_at or datetime.now(timezone.utc),
    )


@router.post("/api/payments/webhook", response_model=WebhookAckResponse)
@router.post("/api/webhooks/payments", response_model=WebhookAckResponse)
async def payment_gateway_webhook(
    request: Request,
    token: Optional[str] = Query(default=None),
    data_id: Optional[str] = Query(default=None, alias="data.id"),
    topic_id: Optional[str] = Query(default=None, alias="id"),
    x_signature: Optional[str] = Header(default=None),
    x_request_id: Optional[str] = Header(default=None),
    x_webhook_secret: Optional[str] = Header(default=None),
    asaas_access_token: Optional[str] = Header(default=None),
    stripe_signature: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
) -> WebhookAckResponse:
    """Mercado Pago & legacy Asaas/Stripe webhook endpoint with server-to-server verification."""
    raw_body = await request.body()
    body: dict[str, Any] = {}
    if raw_body:
        try:
            parsed = json.loads(raw_body)
            if isinstance(parsed, dict):
                body = parsed
        except ValueError:
            body = {}

    data_section = body.get("data") if isinstance(body.get("data"), dict) else {}
    body_data_id = str(data_section.get("id") or "").strip()

    settings = get_settings()
    mp_wh_secret = settings.MERCADOPAGO_WEBHOOK_SECRET.strip()
    is_mp_auth = _verify_mp_webhook_auth(
        secret=mp_wh_secret,
        query_token=token,
        x_signature=x_signature,
        x_request_id=x_request_id,
        data_id=(data_id or body_data_id),
    )

    legacy_secret = settings.PAYMENT_WEBHOOK_SECRET.strip()
    provided_legacy = x_webhook_secret or asaas_access_token or stripe_signature or ""
    legacy_allowed = bool(legacy_secret) and not (
        settings.is_production and legacy_secret == DEFAULT_DEV_WEBHOOK_SECRET
    )
    is_legacy_auth = (
        legacy_allowed
        and bool(provided_legacy)
        and hmac.compare_digest(provided_legacy, legacy_secret)
    )

    if is_mp_auth:
        auth_mode = "MERCADOPAGO"
    elif is_legacy_auth:
        auth_mode = "LEGACY"
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Assinatura/token do webhook de pagamento inválido.",
        )

    if auth_mode == "MERCADOPAGO":
        mp_type = str(body.get("type") or body.get("topic") or "").strip().lower()
        mp_action = str(body.get("action") or "").strip().lower()
        if mp_type and mp_type != "payment" and not mp_action.startswith("payment."):
            return WebhookAckResponse(received=True, payment_status="IGNORED")

        mp_payment_id = str(
            body_data_id
            or (data_id or "").strip()
            or body.get("id")
            or (topic_id or "").strip()
            or ""
        ).strip()
        if not mp_payment_id:
            return WebhookAckResponse(received=True, payment_status="IGNORED")

        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", mp_payment_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Identificador de pagamento Mercado Pago inválido.",
            )

        mp_token = settings.MERCADOPAGO_ACCESS_TOKEN.strip()
        if not mp_token:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MERCADOPAGO_ACCESS_TOKEN não configurado para consultar pagamento.",
            )

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                mp_resp = await client.get(
                    f"{MERCADOPAGO_PAYMENTS_URL}/{mp_payment_id}",
                    headers={"Authorization": f"Bearer {mp_token}"},
                )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Falha ao consultar status do pagamento no Mercado Pago.",
            ) from exc

        if mp_resp.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Mercado Pago retornou erro ao consultar pagamento (HTTP {mp_resp.status_code}).",
            )

        try:
            mp_payment = mp_resp.json()
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Resposta inválida do Mercado Pago ao consultar pagamento.",
            ) from exc

        if not isinstance(mp_payment, dict):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Formato inesperado da resposta do Mercado Pago.",
            )

        mp_status = str(mp_payment.get("status") or "").strip().lower()
        external_ref = str(mp_payment.get("external_reference") or "").strip()
        confirmed_charge_id = str(mp_payment.get("id") or mp_payment_id).strip()

        if mp_status != "approved":
            return WebhookAckResponse(
                received=True,
                payment_status=mp_status.upper() or "PENDING",
                public_token=external_ref or None,
            )

        audit_case = None
        if external_ref:
            audit_case = session.exec(
                select(AuditCase).where(AuditCase.public_token == external_ref)
            ).first()
        if audit_case is None and confirmed_charge_id:
            audit_case = session.exec(
                select(AuditCase).where(AuditCase.external_charge_id == confirmed_charge_id)
            ).first()
        if audit_case is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Auditoria referenciada no webhook Mercado Pago não encontrada.",
            )

        if audit_case.is_unlocked and audit_case.payment_status == "PAID":
            return WebhookAckResponse(
                received=True,
                payment_status="PAID",
                public_token=audit_case.public_token,
                tenant_id=audit_case.tenant_id,
            )

        _mark_audit_paid(
            session,
            audit_case,
            provider="MERCADOPAGO",
            channel="WEBHOOK:MERCADOPAGO_APPROVED",
            charge_id=confirmed_charge_id or None,
        )
        return WebhookAckResponse(
            received=True,
            payment_status="PAID",
            public_token=audit_case.public_token,
            tenant_id=audit_case.tenant_id,
        )

    # Legacy Asaas / Stripe flow (non-default secret in production)
    asaas_event = str(body.get("event", "")).upper()
    stripe_type = str(body.get("type", "")).lower()

    confirmed_asaas = asaas_event in {"PAYMENT_CONFIRMED", "PAYMENT_RECEIVED"}
    confirmed_stripe = stripe_type in {"checkout.session.completed", "payment_intent.succeeded"}
    if not (confirmed_asaas or confirmed_stripe):
        return WebhookAckResponse(received=True, payment_status="IGNORED")

    payment_obj = body.get("payment") if isinstance(body.get("payment"), dict) else {}
    stripe_obj = (
        body.get("data", {}).get("object", {})
        if isinstance(body.get("data"), dict)
        and isinstance(body.get("data", {}).get("object"), dict)
        else {}
    )
    stripe_meta = (
        stripe_obj.get("metadata", {}) if isinstance(stripe_obj.get("metadata"), dict) else {}
    )

    tenant_id_raw = stripe_meta.get("tenant_id") or body.get("tenant_id")
    if tenant_id_raw is not None:
        tenant = session.get(AccountingTenant, int(tenant_id_raw))
        if tenant is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant não encontrado.")
        tenant.plan_status = "PAID"
        session.add(tenant)
        for audit in session.exec(select(AuditCase).where(AuditCase.tenant_id == tenant.id)).all():
            audit.is_unlocked = True
            audit.payment_status = "PAID"
            audit.payment_provider = "STRIPE" if confirmed_stripe else "ASAAS"
            audit.unlock_channel = "WEBHOOK_TENANT_PLAN"
            if audit.unlocked_at is None:
                audit.unlocked_at = datetime.now(timezone.utc)
            session.add(audit)
        session.commit()
        return WebhookAckResponse(
            received=True,
            payment_status="PAID",
            tenant_id=tenant.id,
        )

    charge_id = str(payment_obj.get("id") or stripe_obj.get("id") or "").strip()
    ref_token = str(
        payment_obj.get("externalReference")
        or stripe_obj.get("client_reference_id")
        or stripe_meta.get("public_token")
        or body.get("public_token")
        or ""
    ).strip()

    audit_case = None
    if ref_token:
        audit_case = session.exec(
            select(AuditCase).where(AuditCase.public_token == ref_token)
        ).first()
    if audit_case is None and charge_id:
        audit_case = session.exec(
            select(AuditCase).where(AuditCase.external_charge_id == charge_id)
        ).first()
    if audit_case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Auditoria referenciada no webhook não encontrada.",
        )

    provider = "STRIPE" if confirmed_stripe else "ASAAS"
    _mark_audit_paid(
        session,
        audit_case,
        provider=provider,
        channel=f"WEBHOOK:{asaas_event or stripe_type}",
        charge_id=charge_id or None,
    )
    return WebhookAckResponse(
        received=True,
        payment_status="PAID",
        public_token=audit_case.public_token,
        tenant_id=audit_case.tenant_id,
    )


@router.put("/api/public/audits/{public_token}/white-label")
def update_audit_white_label(
    public_token: str,
    payload: WhiteLabelUpdateRequest,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> dict[str, str]:
    """Configure White-Label accounting firm header for a specific audit's PDF dossier."""
    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada.")
    _verify_cross_tenant(audit_case, auth_tenant)

    clean_name = payload.firm_name.strip()
    if not clean_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Nome do escritório é obrigatório.",
        )
    try:
        clean_cnpj = normalize_cnpj(payload.firm_cnpj)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    audit_case.white_label_firm_name = clean_name
    audit_case.white_label_firm_cnpj = clean_cnpj
    session.add(audit_case)
    session.commit()
    return {
        "public_token": audit_case.public_token,
        "white_label_firm_name": clean_name,
        "white_label_firm_cnpj": clean_cnpj,
    }
