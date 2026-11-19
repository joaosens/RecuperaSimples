"""Testes unitários da matemática exata do Anexo I (LC 123/2006) e SELIC."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.modules.simples_recovery_engine.calculator import run_simples_audit_calculation
from app.modules.tax_knowledge_base.anexo1_tables import calculate_anexo1_effective_rates
from app.modules.tax_knowledge_base.selic_rates import calculate_selic_factor
from app.modules.xml_batch_ingestor.access_key import build_access_key
from app.modules.xml_batch_ingestor.nfe_nfce_parser import parse_xml_batch
from scripts.generate_fiscal_fixtures import FixtureItemSpec, build_nfe_xml


def test_all_six_anexo1_brackets_exact_decimal_math() -> None:
    # 1ª Faixa: RBT12 <= R$ 180.000,00 -> Alíquota efetiva fixa 4,00%
    r1 = calculate_anexo1_effective_rates(15_000_000)
    assert r1.bracket == 1
    assert r1.effective_rate == Decimal("0.04")
    assert r1.icms_share == Decimal("0.34")
    assert r1.cofins_share == Decimal("0.1274")
    assert r1.pis_share == Decimal("0.0276")
    assert r1.sublimite_icms_outside_das is False

    # 2ª Faixa: R$ 270.000,00 -> (270000*0.073 - 5940)/270000 = 0.051
    r2 = calculate_anexo1_effective_rates(27_000_000)
    assert r2.bracket == 2
    assert r2.effective_rate == Decimal("0.051")
    assert r2.icms_share == Decimal("0.34")

    # 3ª Faixa: R$ 600.000,00 -> (600000*0.095 - 13860)/600000 = 0.0719
    r3 = calculate_anexo1_effective_rates(60_000_000)
    assert r3.bracket == 3
    assert r3.effective_rate == Decimal("0.0719")
    assert r3.icms_share == Decimal("0.335")

    # 4ª Faixa: R$ 1.200.000,00 -> (1200000*0.107 - 22500)/1200000 = 0.08825
    r4 = calculate_anexo1_effective_rates(120_000_000)
    assert r4.bracket == 4
    assert r4.effective_rate == Decimal("0.08825")
    assert r4.effective_rate_bps == 883
    assert r4.tau_pis == Decimal("0.08825") * Decimal("0.0276")
    assert r4.tau_cofins == Decimal("0.08825") * Decimal("0.1274")
    assert r4.tau_icms == Decimal("0.08825") * Decimal("0.335")

    # 5ª Faixa: R$ 2.400.000,00 -> (2400000*0.143 - 87300)/2400000 = 0.106625
    r5 = calculate_anexo1_effective_rates(240_000_000)
    assert r5.bracket == 5
    assert r5.effective_rate == Decimal("0.106625")
    assert r5.icms_share == Decimal("0.335")

    # 6ª Faixa (Sublimite estadual): R$ 4.000.000,00 -> P_ICMS DEVE SER ZERO!
    r6 = calculate_anexo1_effective_rates(400_000_000)
    assert r6.bracket == 6
    assert r6.effective_rate == Decimal("0.0955")
    assert r6.icms_share == Decimal("0")
    assert r6.tau_icms == Decimal("0")
    assert r6.cofins_share == Decimal("0.2827")
    assert r6.pis_share == Decimal("0.0613")
    assert r6.sublimite_icms_outside_das is True


def test_invalid_rbt12_rejected() -> None:
    with pytest.raises(ValueError):
        calculate_anexo1_effective_rates(0)
    with pytest.raises(ValueError):
        calculate_anexo1_effective_rates(480_000_001)


def test_sixth_bracket_never_generates_icms_st_recovery() -> None:
    key = build_access_key(
        uf_code="35",
        aamm="2510",
        cnpj="12345678000190",
        model="65",
        series=1,
        number=500,
        numeric_code=12345678,
    )
    xml_bytes = build_nfe_xml(
        access_key=key,
        uf_code="35",
        cnpj="12345678000190",
        company_name="ATACADO SUBLIMITE LTDA",
        model="65",
        series=1,
        number=500,
        issue_date="2025-10-15",
        items=[
            FixtureItemSpec("P01", "DIPIRONA 1G", "30049099", "5405", "500", 10000, qty=1),
        ],
    )
    batch = parse_xml_batch([("nota.xml", xml_bytes)])
    calc = run_simples_audit_calculation(batch=batch, rbt12_cents=400_000_000)

    assert calc.rates.bracket == 6
    assert calc.icms_st_recoverable_cents == 0
    assert calc.pis_recoverable_cents > 0
    assert calc.cofins_recoverable_cents > 0


def test_selic_factor_accumulates_months_plus_one_percent() -> None:
    factor = calculate_selic_factor("2025-09", reference_competency="2026-11")
    assert isinstance(factor, Decimal)
    assert factor > Decimal("0.10")
    assert calculate_selic_factor("2026-11", reference_competency="2026-11") == Decimal("0")
