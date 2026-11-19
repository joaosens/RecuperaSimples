"""Comprehensive hardening, multi-tenant JWT, paywall 402/webhooks, white-label PDF, and fiscal edge-case tests."""

from __future__ import annotations

import ast
import hashlib
import hmac
import io
import re
import zipfile
import zlib
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlmodel import SQLModel, create_engine

import app.api.routes_payments as routes_payments_module
import app.db as db_module
from app.auth import create_access_token
from app.config import get_settings
from app.main import create_app
from app.modules.xml_batch_ingestor.access_key import build_access_key
from app.modules.xml_batch_ingestor.nfe_nfce_parser import XmlSecurityError, parse_xml_batch
from app.modules.xml_batch_ingestor.zip_guard import ZipSecurityError, extract_xml_files_from_zip
from scripts.generate_fiscal_fixtures import FixtureItemSpec, build_nfe_xml, generate_all_fixtures


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_hardening.db"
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


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Decompress PDF FlateDecode streams and extract literal strings for assertions."""
    chunks: list[str] = [pdf_bytes.decode("latin-1", errors="ignore")]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, flags=re.DOTALL):
        raw_stream = match.group(1)
        try:
            decompressed = zlib.decompress(raw_stream).decode("latin-1", errors="ignore")
            chunks.append(decompressed)
        except zlib.error:
            pass
    return "\n".join(chunks)


def test_ast_zero_float_across_app_and_scripts() -> None:
    """Guarantee zero float literals or float() calls in financial/tax code."""
    project_root = Path(__file__).resolve().parents[2]
    scan_dirs = [project_root / "backend" / "app", project_root / "scripts"]
    allowed_layout_files = {"pdf_opinion.py"}
    violations: list[str] = []

    for base_dir in scan_dirs:
        for py_file in base_dir.rglob("*.py"):
            if py_file.name in allowed_layout_files:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, float):
                    violations.append(f"{py_file.name}:{node.lineno}: float literal {node.value}")
                elif (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "float"
                ):
                    violations.append(f"{py_file.name}:{node.lineno}: float() call")

    assert not violations, f"Float usage forbidden: {violations}"


def test_multitenant_jwt_auth_isolation_and_portfolio(client: TestClient, tmp_path: Path) -> None:
    # 1. Strict 401 when unauthenticated on protected routes
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/tenant/portfolio").status_code == 401
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code
        == 401
    )

    # Expired JWT -> 401
    expired = create_access_token(user_id=1, tenant_id=1, email="x@y.com", expires_minutes=-5)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # 2. 1-click Demo Login works and has populated portfolio
    demo_res = client.post("/api/auth/demo-login")
    assert demo_res.status_code == 200
    demo_data = demo_res.json()
    assert demo_data["tenant"]["slug"] == "demo-contabilidade"
    demo_headers = {"Authorization": f"Bearer {demo_data['access_token']}"}
    demo_port = client.get("/api/tenant/portfolio", headers=demo_headers)
    assert demo_port.status_code == 200
    assert demo_port.json()["kpis"]["total_audits"] >= 2

    # 3. Register Tenant A and Tenant B
    reg_a = client.post(
        "/api/auth/register",
        json={
            "firm_name": "Alfa Contabilidade Ltda",
            "firm_cnpj": "22.333.444/0001-55",
            "full_name": "Ana Contador",
            "email": "ana@alfacontabil.com.br",
            "password": "Password123!",
        },
    )
    assert reg_a.status_code == 201
    tok_a = reg_a.json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}

    reg_b = client.post(
        "/api/auth/register",
        json={
            "firm_name": "Beta Assessoria Contábil",
            "firm_cnpj": "33.444.555/0001-66",
            "full_name": "Bruno Contador",
            "email": "bruno@betacontabil.com.br",
            "password": "Password123!",
        },
    )
    assert reg_b.status_code == 201
    tok_b = reg_b.json()["access_token"]
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    # Login endpoint check
    login_a = client.post(
        "/api/auth/login",
        json={"email": "ana@alfacontabil.com.br", "password": "Password123!"},
    )
    assert login_a.status_code == 200
    assert login_a.json()["tenant"]["firm_name"] == "Alfa Contabilidade Ltda"

    # Tenant A runs an audit
    sample_res = client.post("/api/audits/run-sample/drogaria", headers=hdr_a)
    assert sample_res.status_code == 201
    token_a_audit = sample_res.json()["public_token"]

    # Tenant A sees 1 audit in /api/tenant/portfolio; Tenant B sees 0!
    port_a = client.get("/api/tenant/portfolio", headers=hdr_a).json()
    port_b = client.get("/api/tenant/portfolio", headers=hdr_b).json()
    assert port_a["kpis"]["total_audits"] == 1
    assert port_a["kpis"]["total_cnpjs"] == 1
    assert port_b["kpis"]["total_audits"] == 0
    assert port_b["clients"] == []

    # Cross-tenant access by Tenant B -> 403 Forbidden
    assert client.get(f"/api/public/audits/{token_a_audit}", headers=hdr_b).status_code == 403
    assert client.get(f"/api/public/audits/{token_a_audit}/export-pdf", headers=hdr_b).status_code == 403
    assert client.get(f"/api/public/audits/{token_a_audit}/export-xlsx", headers=hdr_b).status_code == 403


def test_paywall_402_checkout_webhooks_simulate_pix_and_whitelabel_pdf(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    reg = client.post(
        "/api/auth/register",
        json={
            "firm_name": "Consultoria Orion Fiscal Ltda",
            "firm_cnpj": "55.666.777/0001-88",
            "full_name": "Carla Sócia",
            "email": "carla@orionfiscal.com.br",
            "password": "StrongPass99!",
        },
    )
    assert reg.status_code == 201
    hdrs = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Update firm branding via /api/tenant/branding
    upd = client.put(
        "/api/tenant/branding",
        headers=hdrs,
        json={"firm_name": "Orion Tax & Contábil S/S", "firm_cnpj": "66.777.888/0001-99"},
    )
    assert upd.status_code == 200

    # Create audit 1 -> LOCKED -> HTTP 402
    a1 = client.post("/api/audits/run-sample/drogaria", headers=hdrs).json()
    tok1 = a1["public_token"]
    assert client.get(f"/api/public/audits/{tok1}", headers=hdrs).json()["payment_status"] == "LOCKED"
    assert client.get(f"/api/public/audits/{tok1}/export-pdf", headers=hdrs).status_code == 402
    assert client.get(f"/api/public/audits/{tok1}/export-xlsx", headers=hdrs).status_code == 402

    # Checkout dev fallback -> PENDING_PIX -> still HTTP 402
    chk = client.post(
        f"/api/public/audits/{tok1}/checkout",
        headers=hdrs,
        json={"provider": "MERCADOPAGO"},
    )
    assert chk.status_code == 200
    chk_json = chk.json()
    assert chk_json["payment_status"] == "PENDING_PIX"
    assert chk_json["payment_provider"] == "MERCADOPAGO"
    assert chk_json["pix_copy_paste"].startswith("000201")
    assert client.get(f"/api/public/audits/{tok1}/export-pdf", headers=hdrs).status_code == 402

    # Configure Mercado Pago webhook secret + access token for webhook verification
    monkeypatch.setattr(settings, "MERCADOPAGO_ACCESS_TOKEN", "APP_USR-hardening-test-token")
    monkeypatch.setattr(settings, "MERCADOPAGO_WEBHOOK_SECRET", "mp_hardening_wh_secret")

    # Webhook with invalid secret -> 401
    bad_wh = client.post(
        "/api/payments/webhook?token=wrong-secret",
        json={"type": "payment", "data": {"id": "777001"}},
    )
    assert bad_wh.status_code == 401

    a2 = client.post("/api/audits/run-sample/autopecas", headers=hdrs).json()
    tok2 = a2["public_token"]

    payment_ref_map = {
        "777001": tok1,
        "777002": tok2,
    }

    def mp_handler(request: httpx.Request) -> httpx.Response:
        pid = str(request.url).rsplit("/", 1)[-1]
        ref = payment_ref_map.get(pid, "")
        return httpx.Response(
            status_code=200,
            json={
                "id": int(pid),
                "status": "approved",
                "external_reference": ref,
            },
        )

    real_async_client = httpx.AsyncClient
    mock_transport = httpx.MockTransport(mp_handler)
    monkeypatch.setattr(
        routes_payments_module.httpx,
        "AsyncClient",
        lambda *args, **kwargs: real_async_client(*args, **{**kwargs, "transport": mock_transport}),
    )

    # Valid Mercado Pago webhook via token -> PAID + exports 200
    ok_wh = client.post(
        "/api/payments/webhook?token=mp_hardening_wh_secret",
        json={"type": "payment", "data": {"id": "777001"}},
    )
    assert ok_wh.status_code == 200
    assert ok_wh.json()["payment_status"] == "PAID"

    detail1 = client.get(f"/api/public/audits/{tok1}", headers=hdrs).json()
    assert detail1["payment_status"] == "PAID"
    assert detail1["is_unlocked"] is True

    # White-Label PDF reflects updated firm name & CNPJ
    pdf_resp = client.get(
        f"/api/public/audits/{tok1}/export-pdf",
        headers=hdrs,
        params={"firm_name": "Escritório Alpha White-Label", "firm_cnpj": "99888777000166"},
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")
    pdf_text = _extract_pdf_text(pdf_resp.content)
    assert "Alpha White-Label" in pdf_text
    assert "99.888.777/0001-66" in pdf_text

    # Audit 2 -> Mercado Pago HMAC-SHA256 x-signature webhook on alias route
    ts = "1731990000"
    req_id = "req-hardening-2"
    manifest = f"id:777002;request-id:{req_id};ts:{ts};"
    v1_sig = hmac.new(
        b"mp_hardening_wh_secret",
        manifest.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    wh_mp_hmac = client.post(
        "/api/webhooks/payments",
        headers={"x-signature": f"ts={ts},v1={v1_sig}", "x-request-id": req_id},
        json={"type": "payment", "data": {"id": "777002"}},
    )
    assert wh_mp_hmac.status_code == 200
    assert wh_mp_hmac.json()["payment_status"] == "PAID"

    # Audit 3 -> Dev Simulate Pix button
    a3 = client.post("/api/audits/run-sample/bebidas", headers=hdrs).json()
    tok3 = a3["public_token"]
    sim = client.post(f"/api/public/audits/{tok3}/simulate-pix", headers=hdrs)
    assert sim.status_code == 200
    assert sim.json()["payment_status"] == "PAID"
    assert client.get(f"/api/public/audits/{tok3}/export-xlsx", headers=hdrs).status_code == 200

    # Verify XLSX Memoria_Por_NCM matches API NCM findings cent-for-cent!
    xlsx_resp = client.get(f"/api/public/audits/{tok1}/export-xlsx", headers=hdrs)
    assert xlsx_resp.status_code == 200
    wb = load_workbook(io.BytesIO(xlsx_resp.content))
    ws_ncm = wb["Memoria_Por_NCM"]
    xlsx_ncm_totals: dict[str, Decimal] = {}
    for row in range(5, ws_ncm.max_row + 1):
        ncm_fmt = str(ws_ncm.cell(row=row, column=1).value)
        total_val = Decimal(str(ws_ncm.cell(row=row, column=10).value)).quantize(Decimal("0.01"))
        xlsx_ncm_totals[ncm_fmt] = total_val

    api_ncm_totals = {
        f["formatted_ncm"]: (Decimal(f["total_credit_cents"]) / Decimal("100")).quantize(Decimal("0.01"))
        for f in detail1["sample_unlocked_findings"]
    }
    assert xlsx_ncm_totals == api_ncm_totals


def test_security_and_brazilian_fiscal_xml_edge_cases(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Nested ZIP & Windows C: path traversal blocked
    nested_buf = io.BytesIO()
    with zipfile.ZipFile(nested_buf, "w") as zf:
        zf.writestr("inner.zip", b"PK\x03\x04dummy")
    with pytest.raises(ZipSecurityError):
        extract_xml_files_from_zip(nested_buf.getvalue())

    win_drive_buf = io.BytesIO()
    with zipfile.ZipFile(win_drive_buf, "w") as zf:
        zf.writestr("C:/evil.xml", b"<root/>")
    with pytest.raises(ZipSecurityError):
        extract_xml_files_from_zip(win_drive_buf.getvalue())

    # 2. Raw .xml batch count limit enforced via upload route
    settings = get_settings()
    monkeypatch.setattr(settings, "MAX_ZIP_FILES", 2)
    files_over_limit = [("files", (f"f{i}.xml", b"<root/>", "text/xml")) for i in range(4)]
    over_res = client.post(
        "/api/audits/upload",
        data={"company_name": "Teste Limite", "cnpj": "12345678000190", "rbt12_cents": "120000000"},
        files=files_over_limit,
    )
    assert over_res.status_code == 400
    monkeypatch.setattr(settings, "MAX_ZIP_FILES", 5000)

    # Normal small upload with blank company_name -> 422
    k1 = build_access_key(
        uf_code="35",
        aamm="2510",
        cnpj="12345678000190",
        model="65",
        series=1,
        number=1,
        numeric_code=10000001,
    )
    xml1 = build_nfe_xml(
        access_key=k1,
        uf_code="35",
        cnpj="12345678000190",
        company_name="FARMÁCIA AÇÃO & SAÚDE LTDA",
        model="65",
        series=1,
        number=1,
        issue_date="2025-10-10",
        items=[FixtureItemSpec("1", "DIPIRONA – 500MG — CX €", "30049099", "5405", "500", 10000)],
    )
    blank_name_res = client.post(
        "/api/audits/upload",
        data={"company_name": "   ", "cnpj": "12345678000190", "rbt12_cents": "120000000"},
        files=[("files", ("nfe.xml", xml1, "text/xml"))],
    )
    assert blank_name_res.status_code == 422

    # 3. CP1252 / ISO-8859-1 / UTF-8-BOM + cStat=150 (contingency authorized) + 110112 + rejected 501 cancel + inutNFe + denegada 301
    k_150 = build_access_key(
        uf_code="35", aamm="2510", cnpj="12345678000190", model="65", series=1, number=10, numeric_code=10000010
    )
    k_prot_canc = build_access_key(
        uf_code="35", aamm="2510", cnpj="12345678000190", model="65", series=1, number=11, numeric_code=10000011
    )
    k_110112 = build_access_key(
        uf_code="35", aamm="2510", cnpj="12345678000190", model="65", series=1, number=12, numeric_code=10000012
    )
    k_deneg = build_access_key(
        uf_code="35", aamm="2510", cnpj="12345678000190", model="55", series=1, number=13, numeric_code=10000013
    )
    k_cp = build_access_key(
        uf_code="35", aamm="2510", cnpj="12345678000190", model="65", series=1, number=14, numeric_code=10000014
    )

    xml_150 = (
        b"\xef\xbb\xbf"
        + build_nfe_xml(
            access_key=k_150,
            uf_code="35",
            cnpj="12345678000190",
            company_name="COMÉRCIO CORAÇÃO",
            model="65",
            series=1,
            number=10,
            issue_date="2025-10-10",
            items=[FixtureItemSpec("P1", "ÁGUA MINERAL — 500ML", "22011000", "5405", "500", 5000)],
        ).replace(b"<cStat>100</cStat>", b"<cStat>150</cStat>")
    )

    # CP1252 encoded XML claiming UTF-8 header + rejected cancellation 501 (must remain active!)
    xml_cp = (
        build_nfe_xml(
            access_key=k_cp,
            uf_code="35",
            cnpj="12345678000190",
            company_name="FARMÁCIA SÃO JOÃO – LTDA",
            model="65",
            series=1,
            number=14,
            issue_date="2025-10-11",
            items=[FixtureItemSpec("P2", "PROTETOR SÃO – FPS50", "33049990", "5405", "500", 7000)],
        )
        .decode("utf-8")
        .encode("cp1252")
    )
    rejected_cancel_501 = f"""<?xml version="1.0" encoding="UTF-8"?>
<procEventoNFe xmlns="http://www.portalfiscal.inf.br/nfe">
  <evento><infEvento><chNFe>{k_cp}</chNFe><tpEvento>110111</tpEvento></infEvento></evento>
  <retEvento><infEvento><cStat>501</cStat><chNFe>{k_cp}</chNFe><tpEvento>110111</tpEvento></infEvento></retEvento>
</procEventoNFe>""".encode("utf-8")

    # Protocol cStat=101 cancelled
    xml_prot_canc = build_nfe_xml(
        access_key=k_prot_canc,
        uf_code="35",
        cnpj="12345678000190",
        company_name="TESTE",
        model="65",
        series=1,
        number=11,
        issue_date="2025-10-10",
        items=[FixtureItemSpec("P3", "CERVEJA", "22030000", "5405", "500", 9000)],
    ).replace(b"<cStat>100</cStat>", b"<cStat>101</cStat>")

    # 110112 Cancelamento por substituicao inside envEvento
    xml_110112_inv = build_nfe_xml(
        access_key=k_110112,
        uf_code="35",
        cnpj="12345678000190",
        company_name="TESTE",
        model="65",
        series=1,
        number=12,
        issue_date="2025-10-10",
        items=[FixtureItemSpec("P4", "CERVEJA", "22030000", "5405", "500", 9000)],
    )
    env_110112 = f"""<?xml version="1.0" encoding="UTF-8"?>
<envEvento xmlns="http://www.portalfiscal.inf.br/nfe">
  <evento><infEvento><chNFe>{k_110112}</chNFe><tpEvento>110112</tpEvento></infEvento></evento>
</envEvento>""".encode("utf-8")

    # Denegada 301 & Inut 102
    xml_deneg = build_nfe_xml(
        access_key=k_deneg,
        uf_code="35",
        cnpj="12345678000190",
        company_name="TESTE",
        model="55",
        series=1,
        number=13,
        issue_date="2025-10-10",
        items=[FixtureItemSpec("P5", "PNEU", "40111000", "5405", "500", 9000)],
    ).replace(b"<cStat>100</cStat>", b"<cStat>301</cStat>")
    xml_inut = b"""<?xml version="1.0" encoding="UTF-8"?><procInutNFe><retInutNFe><infInut><cStat>102</cStat></infInut></retInutNFe></procInutNFe>"""

    batch = parse_xml_batch(
        [
            ("nfe150.xml", xml_150),
            ("cp1252.xml", xml_cp),
            ("rej_cancel.xml", rejected_cancel_501),
            ("prot_canc.xml", xml_prot_canc),
            ("inv_110112.xml", xml_110112_inv),
            ("env_110112.xml", env_110112),
            ("deneg.xml", xml_deneg),
            ("inut.xml", xml_inut),
        ]
    )

    active_keys = {inv.access_key for inv in batch.invoices}
    assert active_keys == {k_150, k_cp}
    assert batch.cancelled_ignored_count == 2  # prot 101 + envEvento 110112
    assert batch.non_authorized_ignored_count == 2  # deneg 301 + procInutNFe 102
