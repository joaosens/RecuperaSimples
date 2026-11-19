"""Testes de produção SaaS e integração Pix Mercado Pago com httpx mockado."""

from __future__ import annotations

import hashlib
import hmac
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine

import app.api.routes_payments as routes_payments_module
import app.db as db_module
from app.config import get_settings
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_mp_prod.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(db_module, "engine", test_engine)

    import app.main as main_module

    monkeypatch.setattr(main_module, "engine", test_engine)
    SQLModel.metadata.create_all(test_engine)

    app = create_app()
    with TestClient(app) as tc:
        yield tc


def _register_tenant_headers(client: TestClient) -> dict[str, str]:
    reg = client.post(
        "/api/auth/register",
        json={
            "firm_name": "Contabilidade Mercado Ltda",
            "firm_cnpj": "11.222.333/0001-44",
            "full_name": "Marcos Sócio",
            "email": "marcos@contabilidademercado.com.br",
            "password": "ProdPassword123!",
        },
    )
    assert reg.status_code == 201, reg.text
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}


def test_mercadopago_pix_checkout_creates_qr_and_persists(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ENV", "production")
    monkeypatch.setattr(settings, "MERCADOPAGO_ACCESS_TOKEN", "APP_USR-mp-test-token-001")
    monkeypatch.setattr(settings, "MERCADOPAGO_WEBHOOK_SECRET", "mp_wh_secret_999")
    monkeypatch.setattr(settings, "PUBLIC_API_URL", "https://api.recuperasimples.com.br")

    hdrs = _register_tenant_headers(client)
    created = client.post("/api/audits/run-sample/drogaria", headers=hdrs)
    assert created.status_code == 201, created.text
    public_token = created.json()["public_token"]

    captured_requests: list[tuple[httpx.Request, bytes]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        raw_body = request.content
        captured_requests.append((request, raw_body))
        attempt_num = len(captured_requests)
        return httpx.Response(
            status_code=201,
            json={
                "id": 1234567890 + attempt_num,
                "status": "pending",
                "point_of_interaction": {
                    "transaction_data": {
                        "qr_code": f"00020101021226890014br.gov.bcb.pix2567pix.mercadopago.com/qr/{attempt_num}",
                        "qr_code_base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
                    }
                },
            },
        )

    real_async_client = httpx.AsyncClient
    mock_transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        routes_payments_module.httpx,
        "AsyncClient",
        lambda *args, **kwargs: real_async_client(*args, **{**kwargs, "transport": mock_transport}),
    )

    # 1ª tentativa com payer_email e PUBLIC_API_URL HTTPS
    chk1 = client.post(
        f"/api/public/audits/{public_token}/checkout",
        headers=hdrs,
        json={"payer_email": "financeiro@drogaria.com.br"},
    )
    assert chk1.status_code == 200, chk1.text
    chk1_data = chk1.json()
    assert chk1_data["payment_provider"] == "MERCADOPAGO"
    assert chk1_data["payment_status"] == "PENDING_PIX"
    assert chk1_data["external_charge_id"] == "1234567891"
    assert chk1_data["amount_cents"] == settings.UNLOCK_PRICE_CENTS
    assert "pix.mercadopago.com/qr/1" in chk1_data["pix_copy_paste"]
    assert chk1_data["pix_qr_base64"].startswith("iVBORw0KGgo")

    req1, raw1 = captured_requests[0]
    assert req1.method == "POST"
    assert str(req1.url) == "https://api.mercadopago.com/v1/payments"
    assert req1.headers["authorization"] == "Bearer APP_USR-mp-test-token-001"
    assert req1.headers["x-idempotency-key"] == f"{public_token}-1"
    assert b'"transaction_amount": 297.00' in raw1
    body1 = json.loads(raw1)
    assert Decimal(str(body1["transaction_amount"])) == Decimal("297.00")
    assert body1["payment_method_id"] == "pix"
    assert body1["external_reference"] == public_token
    assert (
        body1["notification_url"]
        == "https://api.recuperasimples.com.br/api/payments/webhook?token=mp_wh_secret_999"
    )
    assert body1["payer"] == {"email": "financeiro@drogaria.com.br"}

    # Verifica persistência no GET público e paywall ainda ativo (HTTP 402)
    detail = client.get(f"/api/public/audits/{public_token}", headers=hdrs).json()
    assert detail["is_unlocked"] is False
    assert detail["payment_status"] == "PENDING_PIX"
    assert detail["payment_provider"] == "MERCADOPAGO"
    assert detail["external_charge_id"] == "1234567891"
    assert detail["pix_copy_paste"] == chk1_data["pix_copy_paste"]
    assert detail["pix_qr_base64"] == chk1_data["pix_qr_base64"]
    assert client.get(f"/api/public/audits/{public_token}/export-xlsx", headers=hdrs).status_code == 402
    assert client.get(f"/api/public/audits/{public_token}/export-pdf", headers=hdrs).status_code == 402

    # 2ª tentativa sem payer_email e com PUBLIC_API_URL HTTP (não-HTTPS omite notification_url)
    monkeypatch.setattr(settings, "PUBLIC_API_URL", "http://localhost:8000")
    chk2 = client.post(
        f"/api/public/audits/{public_token}/checkout",
        headers=hdrs,
        json={},
    )
    assert chk2.status_code == 200, chk2.text
    req2, raw2 = captured_requests[1]
    assert req2.headers["x-idempotency-key"] == f"{public_token}-2"
    body2 = json.loads(raw2)
    assert body2["payer"] == {"email": "cliente@recuperasimples.com.br"}
    assert "notification_url" not in body2


def test_mercadopago_webhook_verification_unlock_and_idempotency(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ENV", "production")
    monkeypatch.setattr(settings, "MERCADOPAGO_ACCESS_TOKEN", "APP_USR-mp-wh-token")
    monkeypatch.setattr(settings, "MERCADOPAGO_WEBHOOK_SECRET", "mp_secret_key_prod")

    hdrs = _register_tenant_headers(client)
    created = client.post("/api/audits/run-sample/autopecas", headers=hdrs)
    assert created.status_code == 201, created.text
    public_token = created.json()["public_token"]

    # Credenciais ausentes ou inválidas -> 401
    assert (
        client.post(
            "/api/payments/webhook",
            json={"type": "payment", "data": {"id": "999888777"}},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/payments/webhook?token=invalido",
            json={"type": "payment", "data": {"id": "999888777"}},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/payments/webhook",
            headers={"x-signature": "ts=1731990000,v1=deadbeef"},
            json={"type": "payment", "data": {"id": "999888777"}},
        ).status_code
        == 401
    )

    mp_lookup_status: dict[str, Any] = {"status": "pending"}
    get_calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        get_calls.append(request)
        return httpx.Response(
            status_code=200,
            json={
                "id": 999888777,
                "status": mp_lookup_status["status"],
                "external_reference": public_token,
            },
        )

    real_async_client = httpx.AsyncClient
    mock_transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        routes_payments_module.httpx,
        "AsyncClient",
        lambda *args, **kwargs: real_async_client(*args, **{**kwargs, "transport": mock_transport}),
    )

    # 1. Pagamento ainda pendente no Mercado Pago -> mantém bloqueado
    wh_pending = client.post(
        "/api/payments/webhook?token=mp_secret_key_prod",
        json={"type": "payment", "action": "payment.created", "data": {"id": "999888777"}},
    )
    assert wh_pending.status_code == 200, wh_pending.text
    assert wh_pending.json()["payment_status"] == "PENDING"
    assert client.get(f"/api/public/audits/{public_token}", headers=hdrs).json()["is_unlocked"] is False
    assert client.get(f"/api/public/audits/{public_token}/export-xlsx", headers=hdrs).status_code == 402

    # 2. Pagamento aprovado no Mercado Pago -> libera auditoria e exports
    mp_lookup_status["status"] = "approved"
    wh_approved = client.post(
        "/api/payments/webhook?token=mp_secret_key_prod",
        json={"type": "payment", "action": "payment.updated", "data": {"id": "999888777"}},
    )
    assert wh_approved.status_code == 200, wh_approved.text
    assert wh_approved.json()["payment_status"] == "PAID"
    assert wh_approved.json()["public_token"] == public_token
    assert get_calls[-1].method == "GET"
    assert str(get_calls[-1].url) == "https://api.mercadopago.com/v1/payments/999888777"
    assert get_calls[-1].headers["authorization"] == "Bearer APP_USR-mp-wh-token"

    audit_after = client.get(f"/api/public/audits/{public_token}", headers=hdrs).json()
    assert audit_after["is_unlocked"] is True
    assert audit_after["payment_status"] == "PAID"
    assert audit_after["payment_provider"] == "MERCADOPAGO"
    assert audit_after["external_charge_id"] == "999888777"
    unlocked_at_first = audit_after["unlocked_at"]
    assert unlocked_at_first is not None

    assert client.get(f"/api/public/audits/{public_token}/export-xlsx", headers=hdrs).status_code == 200
    assert client.get(f"/api/public/audits/{public_token}/export-pdf", headers=hdrs).status_code == 200

    # 3. Idempotência com x-signature direto e HMAC-SHA256 oficial do Mercado Pago
    wh_idem_direct = client.post(
        "/api/payments/webhook",
        headers={"x-signature": "mp_secret_key_prod"},
        json={"type": "payment", "data": {"id": "999888777"}},
    )
    assert wh_idem_direct.status_code == 200
    assert wh_idem_direct.json()["payment_status"] == "PAID"

    ts = "1731990000"
    req_id = "req-mp-123"
    manifest = f"id:999888777;request-id:{req_id};ts:{ts};"
    v1_sig = hmac.new(
        b"mp_secret_key_prod",
        manifest.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    wh_idem_hmac = client.post(
        "/api/payments/webhook",
        headers={"x-signature": f"ts={ts},v1={v1_sig}", "x-request-id": req_id},
        json={"type": "payment", "data": {"id": "999888777"}},
    )
    assert wh_idem_hmac.status_code == 200
    assert wh_idem_hmac.json()["payment_status"] == "PAID"

    # 4. Payload com id no nível raiz também funciona idempotentemente
    wh_root_id = client.post(
        "/api/payments/webhook?token=mp_secret_key_prod",
        json={"id": "999888777"},
    )
    assert wh_root_id.status_code == 200
    assert wh_root_id.json()["payment_status"] == "PAID"

    audit_final = client.get(f"/api/public/audits/{public_token}", headers=hdrs).json()
    assert audit_final["unlocked_at"] == unlocked_at_first


@pytest.mark.parametrize("env_val", ["production", "prod"])
def test_production_blocks_unlock_demo_login_simulate_pix_and_unconfigured_checkout(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    env_val: str,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ENV", env_val)
    monkeypatch.setattr(settings, "MERCADOPAGO_ACCESS_TOKEN", "")

    hdrs = _register_tenant_headers(client)
    created = client.post("/api/audits/run-sample/bebidas", headers=hdrs)
    assert created.status_code == 201, created.text
    public_token = created.json()["public_token"]

    unlock_res = client.post(
        f"/api/public/audits/{public_token}/unlock",
        headers=hdrs,
        json={"payment_method": "PIX_INSTANTANEO"},
    )
    assert unlock_res.status_code == 403

    demo_res = client.post("/api/auth/demo-login")
    assert demo_res.status_code == 403

    sim_res = client.post(
        f"/api/public/audits/{public_token}/simulate-pix",
        headers=hdrs,
    )
    assert sim_res.status_code == 403

    chk_res = client.post(
        f"/api/public/audits/{public_token}/checkout",
        headers=hdrs,
        json={"provider": "MERCADOPAGO"},
    )
    assert chk_res.status_code == 503

    audit_state = client.get(f"/api/public/audits/{public_token}", headers=hdrs).json()
    assert audit_state["is_unlocked"] is False
    assert client.get(f"/api/public/audits/{public_token}/export-pdf", headers=hdrs).status_code == 402
