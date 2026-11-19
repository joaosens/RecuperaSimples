"""Testes do catálogo determinístico NCM Monofásico e controles negativos obrigatórios."""

from __future__ import annotations

from app.modules.tax_knowledge_base.monofasico_catalog import (
    MONOFASICO_RULES,
    classify_ncm,
    search_ncm_catalog,
)


def test_catalog_has_at_least_60_real_rules() -> None:
    assert len(MONOFASICO_RULES) >= 60


def test_positive_monofasico_classification_across_all_five_sectors() -> None:
    cases = [
        ("2203.00.00", "BEBIDAS_FRIAS", "13.097/2015"),
        ("22021000", "BEBIDAS_FRIAS", "13.097/2015"),
        ("22011000", "BEBIDAS_FRIAS", "13.097/2015"),
        ("30049099", "FARMACIA_MEDICAMENTOS", "10.147/2000"),
        ("3004.20.99", "FARMACIA_MEDICAMENTOS", "10.147/2000"),
        ("33049990", "PERFUMARIA_HIGIENE", "10.147/2000"),
        ("33051000", "PERFUMARIA_HIGIENE", "10.147/2000"),
        ("33061000", "PERFUMARIA_HIGIENE", "10.147/2000"),
        ("85071090", "AUTOPECAS_PNEUS", "10.485/2002"),
        ("87083019", "AUTOPECAS_PNEUS", "10.485/2002"),
        ("40111000", "AUTOPECAS_PNEUS", "10.485/2002"),
        ("27101259", "COMBUSTIVEIS_GLP", "9.718/1998"),
        ("27111910", "COMBUSTIVEIS_GLP", "9.718/1998"),
    ]
    for ncm, expected_sector, law_fragment in cases:
        res = classify_ncm(ncm)
        assert res.is_monofasico is True, f"NCM {ncm} deveria ser monofásico"
        assert res.sector == expected_sector
        assert law_fragment in res.legal_basis


def test_negative_controls_never_marked_monofasico() -> None:
    # Enxaguatório bucal 3306.90.00, arroz 1006.30.21 e suplemento alimentar 2106.90.30 NÃO são monofásicos!
    for ncm in ("33069000", "3306.90.00", "10063021", "21069030", "44029000", "22019000"):
        res = classify_ncm(ncm)
        assert res.is_monofasico is False, f"NCM controle negativo {ncm} jamais pode ser monofásico"


def test_ncm_search_tool_finds_keywords_and_negative_controls() -> None:
    cerveja_hits = search_ncm_catalog("cerveja")
    assert any(item.ncm_code == "22030000" and item.is_monofasico for item in cerveja_hits)

    enxaguatorio_hits = search_ncm_catalog("33069000")
    assert enxaguatorio_hits[0].ncm_code == "33069000"
    assert enxaguatorio_hits[0].is_monofasico is False
