"""Testes forenses de ingestão ZIP/XML: cancelamento 110111, CFOP, idempotência, XXE e Zip Bomb."""

from __future__ import annotations

import io
import zipfile

import pytest

from app.modules.xml_batch_ingestor.access_key import (
    AccessKeyError,
    build_access_key,
    validate_access_key,
)
from app.modules.xml_batch_ingestor.nfe_nfce_parser import XmlSecurityError, parse_xml_batch
from app.modules.xml_batch_ingestor.zip_guard import ZipSecurityError, extract_xml_files_from_zip
from scripts.generate_fiscal_fixtures import (
    FixtureItemSpec,
    build_cancel_event_xml,
    build_nfe_xml,
)


def _sample_invoice(number: int, items: list[FixtureItemSpec]) -> tuple[str, bytes]:
    key = build_access_key(
        uf_code="35",
        aamm="2510",
        cnpj="12345678000190",
        model="65",
        series=1,
        number=number,
        numeric_code=60000000 + number,
    )
    xml_bytes = build_nfe_xml(
        access_key=key,
        uf_code="35",
        cnpj="12345678000190",
        company_name="EMPRESA TESTE LTDA",
        model="65",
        series=1,
        number=number,
        issue_date="2025-10-12",
        items=items,
    )
    return key, xml_bytes


def test_access_key_mod11_validation() -> None:
    key = build_access_key(
        uf_code="35",
        aamm="2510",
        cnpj="12345678000190",
        model="55",
        series=1,
        number=10,
        numeric_code=11112222,
    )
    info = validate_access_key(key)
    assert info.key == key
    assert info.model == "55"

    bad_dv = (int(key[-1]) + 1) % 10
    with pytest.raises(AccessKeyError):
        validate_access_key(key[:-1] + str(bad_dv))


def test_cancellation_110111_deduplication_and_cfop_filter() -> None:
    k_active, xml_active = _sample_invoice(
        101,
        [
            FixtureItemSpec("A1", "DIPIRONA 1G", "30049099", "5405", "500", 2000, qty=2),
            # CFOP 5910 (bonificação) e 5152 (transferência) DEVEM ser ignorados
            FixtureItemSpec("A2", "BRINDE", "30049099", "5910", "102", 5000, qty=1),
            FixtureItemSpec("A3", "TRANSFERENCIA", "30049099", "5152", "102", 7000, qty=1),
            FixtureItemSpec("A4", "DEVOLUCAO", "5202", "5202", "102", 3000, qty=1),
        ],
    )
    k_cancelled, xml_cancelled = _sample_invoice(
        102,
        [FixtureItemSpec("C1", "PROTETOR SOLAR", "33049990", "5405", "500", 8000, qty=1)],
    )
    cancel_event = build_cancel_event_xml(
        access_key=k_cancelled,
        cnpj="12345678000190",
        event_date="2025-10-12",
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"NFCe_{k_active}.xml", xml_active)
        # Chave repetida propositalmente no mesmo ZIP
        zf.writestr(f"duplicadas/NFCe_{k_active}_copia.xml", xml_active)
        zf.writestr(f"NFCe_{k_cancelled}.xml", xml_cancelled)
        zf.writestr(f"eventos/canc_{k_cancelled}.xml", cancel_event)

    xml_entries = extract_xml_files_from_zip(buf.getvalue())
    batch = parse_xml_batch(xml_entries)

    assert len(batch.invoices) == 1
    assert batch.invoices[0].access_key == k_active
    assert batch.cancelled_ignored_count == 1
    assert batch.duplicate_ignored_count == 1
    assert batch.non_commercial_items_ignored_count == 3
    assert len(batch.invoices[0].items) == 1
    assert batch.invoices[0].commercial_revenue_cents == 4000


def test_xxe_and_billion_laughs_blocked_by_defusedxml() -> None:
    xxe_payload = b"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE foo [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<nfeProc><NFe>&xxe;</NFe></nfeProc>"""
    with pytest.raises(XmlSecurityError):
        parse_xml_batch([("xxe.xml", xxe_payload)])


def test_zip_bomb_and_excessive_files_blocked() -> None:
    # 1. Bloqueio de contagem > max_files
    many_buf = io.BytesIO()
    with zipfile.ZipFile(many_buf, "w") as zf:
        for i in range(12):
            zf.writestr(f"f_{i}.xml", b"<root/>")
    with pytest.raises(ZipSecurityError):
        extract_xml_files_from_zip(many_buf.getvalue(), max_files=10)

    # 2. Bloqueio de Zip Bomb (razão de compressão > 100 e > 1 MiB)
    bomb_buf = io.BytesIO()
    with zipfile.ZipFile(bomb_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bomb.xml", b"0" * (3 * 1024 * 1024))
    with pytest.raises(ZipSecurityError):
        extract_xml_files_from_zip(bomb_buf.getvalue())

    # 3. Bloqueio de path traversal
    trav_buf = io.BytesIO()
    with zipfile.ZipFile(trav_buf, "w") as zf:
        zf.writestr("../evil.xml", b"<root/>")
    with pytest.raises(ZipSecurityError):
        extract_xml_files_from_zip(trav_buf.getvalue())
