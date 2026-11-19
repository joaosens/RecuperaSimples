"""Testes E2E da API FastAPI: upload ZIP, Paywall server-side, HTTP 402, unlock e XLSX/PDF."""

from __future__ import annotations

import io
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlmodel import SQLModel, create_engine

import app.db as db_module
from app.main import create_app
from scripts.generate_fiscal_fixtures import generate_all_fixtures


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_recupera.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(db_module, "engine", test_engine)

    import app.main as main_module

    monkeypatch.setattr(main_module, "engine", test_engine)
    SQLModel.metadata.create_all(test_engine)

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_e2e_upload_paywall_unlock_and_exports(client: TestClient, tmp_path: Path) -> None:
    fixtures = generate_all_fixtures(tmp_path / "fixtures")
    drogaria_zip = next(p for p in fixtures if "drogaria" in p.name)

    # 1. Healthcheck
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    # 2. Upload do lote ZIP real da drogaria (35 cupons com 2 cancelamentos 110111 -> 33 válidos)
    with open(drogaria_zip, "rb") as fh:
        upload_resp = client.post(
            "/api/audits/upload",
            data={
                "company_name": "Drogaria E2E Teste Ltda",
                "cnpj": "12.345.678/0001-90",
                "rbt12_cents": "120000000",
                "already_segregated_pis_cofins": "false",
                "already_segregated_icms_st": "false",
            },
            files={"files": (drogaria_zip.name, fh, "application/zip")},
        )
    assert upload_resp.status_code == 201, upload_resp.text
    created = upload_resp.json()
    token = created["public_token"]
    assert created["invoices_processed"] == 33
    assert created["cancelled_ignored_count"] == 2
    assert created["is_unlocked"] is False
    assert created["total_recoverable_cents"] > 0

    # 3. Paywall server-side ANTES do desbloqueio
    locked_resp = client.get(f"/api/public/audits/{token}")
    assert locked_resp.status_code == 200
    locked_data = locked_resp.json()
    assert locked_data["is_unlocked"] is False
    assert locked_data["total_recoverable_cents"] == created["total_recoverable_cents"]
    assert len(locked_data["sample_unlocked_findings"]) == 2
    assert locked_data["locked_findings_count"] > 0
    assert locked_data["competencies"] == []
    assert locked_data["locked_competencies_count"] == 3

    # Verifica mascaramento estrito no servidor (nenhum NCM oculto ou chave de 44 dígitos vaza no JSON!)
    unlocked_ncms = {f["ncm_code"] for f in locked_data["sample_unlocked_findings"]}
    for preview in locked_data["locked_findings_preview"]:
        assert preview["ncm_code"] == "****.**.**"
        assert preview["product_sample"] == "[DESBLOQUEIE O DOSSIÊ PARA VER ESTE ITEM]"
        assert "total_credit_cents" not in preview

    raw_text = locked_resp.text
    # Controle negativo 33069000 nunca aparece como achado de crédito
    assert "33069000" not in unlocked_ncms
    # Nenhuma chave de 44 dígitos da SEFAZ vaza enquanto bloqueado
    assert "3525091234567800019065" not in raw_text

    # 4. Downloads DEVEM retornar HTTP 402 Payment Required antes do desbloqueio
    xlsx_blocked = client.get(f"/api/public/audits/{token}/export-xlsx")
    pdf_blocked = client.get(f"/api/public/audits/{token}/export-pdf")
    assert xlsx_blocked.status_code == 402
    assert pdf_blocked.status_code == 402

    # 5. Desbloqueio via /unlock
    unlock_resp = client.post(
        f"/api/public/audits/{token}/unlock",
        json={"payment_method": "PIX_INSTANTANEO"},
    )
    assert unlock_resp.status_code == 200
    assert unlock_resp.json()["is_unlocked"] is True

    # 6. Após unlock, todas as competências e achados ficam abertos
    open_resp = client.get(f"/api/public/audits/{token}")
    assert open_resp.status_code == 200
    open_data = open_resp.json()
    assert open_data["is_unlocked"] is True
    assert open_data["locked_findings_count"] == 0
    assert len(open_data["sample_unlocked_findings"]) == open_data["total_findings_count"]
    assert len(open_data["competencies"]) == 3

    # 7. Download XLSX: valida aba Quadro_Retificacao_PGDAS e fechamento de 100% dos 4 baldes
    xlsx_resp = client.get(f"/api/public/audits/{token}/export-xlsx")
    assert xlsx_resp.status_code == 200
    wb = load_workbook(io.BytesIO(xlsx_resp.content))
    assert "Quadro_Retificacao_PGDAS" in wb.sheetnames
    assert "Memoria_Por_NCM" in wb.sheetnames
    assert "Auditoria_Chave_a_Chave" in wb.sheetnames

    ws = wb["Quadro_Retificacao_PGDAS"]
    for row_idx in range(5, 8):  # 3 competências nas linhas 5, 6, 7
        bucket_sum = (
            Decimal(str(ws.cell(row=row_idx, column=2).value))
            + Decimal(str(ws.cell(row=row_idx, column=3).value))
            + Decimal(str(ws.cell(row=row_idx, column=4).value))
            + Decimal(str(ws.cell(row=row_idx, column=5).value))
        )
        total_col = Decimal(str(ws.cell(row=row_idx, column=6).value))
        assert bucket_sum == total_col

    # 8. Download PDF válido (%PDF-)
    pdf_resp = client.get(f"/api/public/audits/{token}/export-pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")
    assert len(pdf_resp.content) > 1500
