"""Seed automático: catálogo NCM (60+ regras), lotes SEFAZ e 2 auditorias de demonstração."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlmodel import Session, select

from app.auth import ensure_demo_tenant_and_user
from app.models.entities import AuditCase, NcmTaxRule
from app.modules.tax_knowledge_base.monofasico_catalog import MONOFASICO_RULES
from app.modules.xml_batch_ingestor.zip_guard import extract_xml_files_from_zip
from app.services_audit import ingest_and_persist_audit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_BATCHES_DIR = PROJECT_ROOT / "sample_batches"

SAMPLE_CATALOG = {
    "drogaria": {
        "zip_name": "lote_drogaria_saude_total.zip",
        "company_name": "Drogaria Saúde Total Ltda",
        "cnpj": "12345678000190",
        "default_rbt12_cents": 120_000_000,  # R$ 1.200.000,00 (4ª Faixa)
    },
    "autopecas": {
        "zip_name": "lote_autopecas_motorforte.zip",
        "company_name": "Autopeças MotorForte Comércio Ltda",
        "cnpj": "45987123000155",
        "default_rbt12_cents": 240_000_000,  # R$ 2.400.000,00 (5ª Faixa)
    },
    "bebidas": {
        "zip_name": "lote_emporio_bebidas_express.zip",
        "company_name": "Empório Bebidas Express Ltda",
        "cnpj": "78912345000122",
        "default_rbt12_cents": 95_000_000,  # R$ 950.000,00 (4ª Faixa)
    },
}


def ensure_sample_batches_exist() -> None:
    """Generate sample SEFAZ ZIP files if missing."""
    expected = [SAMPLE_BATCHES_DIR / cfg["zip_name"] for cfg in SAMPLE_CATALOG.values()]
    if all(p.exists() for p in expected):
        return

    scripts_dir = PROJECT_ROOT / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from generate_fiscal_fixtures import generate_all_fixtures

    generate_all_fixtures(SAMPLE_BATCHES_DIR)


def seed_ncm_rules(session: Session) -> int:
    """Insert federal monophasic NCM rules if table is empty or missing entries."""
    existing_prefixes = set(session.exec(select(NcmTaxRule.ncm_prefix)).all())
    inserted = 0
    for rule in MONOFASICO_RULES:
        if rule.ncm_prefix in existing_prefixes:
            continue
        session.add(
            NcmTaxRule(
                ncm_prefix=rule.ncm_prefix,
                match_type=rule.match_type,
                excluded_ncms_csv=",".join(rule.excluded_ncms),
                sector=rule.sector,
                sector_label=rule.sector_label,
                description=rule.description,
                legal_basis=rule.legal_basis,
                notes=rule.notes,
            )
        )
        inserted += 1
    if inserted:
        session.commit()
    return inserted


def run_seed(session: Session, *, force_demo_audits: bool = False) -> dict[str, int]:
    """Seed NCM rules, sample ZIP fixtures, Demo Tenant, and 2 ready-to-inspect demo audits."""
    ensure_sample_batches_exist()
    ncms_inserted = seed_ncm_rules(session)
    demo_tenant, _ = ensure_demo_tenant_and_user(session)

    existing_audits = list(session.exec(select(AuditCase)).all())
    audits_created = 0
    if not existing_audits or force_demo_audits:
        existing_tokens = {a.public_token for a in existing_audits}

        if "demo_drogaria_locked" not in existing_tokens:
            drogaria_zip = (SAMPLE_BATCHES_DIR / SAMPLE_CATALOG["drogaria"]["zip_name"]).read_bytes()
            case_locked = ingest_and_persist_audit(
                session=session,
                company_name=SAMPLE_CATALOG["drogaria"]["company_name"],
                cnpj=SAMPLE_CATALOG["drogaria"]["cnpj"],
                rbt12_cents=int(SAMPLE_CATALOG["drogaria"]["default_rbt12_cents"]),
                already_segregated_pis_cofins=False,
                already_segregated_icms_st=False,
                xml_entries=extract_xml_files_from_zip(drogaria_zip),
                source_label="sample:drogaria",
                is_unlocked=False,
                public_token="demo_drogaria_locked",
                tenant_id=demo_tenant.id,
                white_label_firm_name=demo_tenant.firm_name,
                white_label_firm_cnpj=demo_tenant.firm_cnpj,
            )
            audits_created += 1 if case_locked else 0

        if "demo_autopecas_unlocked" not in existing_tokens:
            autopecas_zip = (SAMPLE_BATCHES_DIR / SAMPLE_CATALOG["autopecas"]["zip_name"]).read_bytes()
            case_unlocked = ingest_and_persist_audit(
                session=session,
                company_name=SAMPLE_CATALOG["autopecas"]["company_name"],
                cnpj=SAMPLE_CATALOG["autopecas"]["cnpj"],
                rbt12_cents=int(SAMPLE_CATALOG["autopecas"]["default_rbt12_cents"]),
                already_segregated_pis_cofins=False,
                already_segregated_icms_st=False,
                xml_entries=extract_xml_files_from_zip(autopecas_zip),
                source_label="sample:autopecas",
                is_unlocked=True,
                public_token="demo_autopecas_unlocked",
                tenant_id=demo_tenant.id,
                white_label_firm_name=demo_tenant.firm_name,
                white_label_firm_cnpj=demo_tenant.firm_cnpj,
            )
            case_unlocked.unlocked_at = datetime.now(timezone.utc)
            case_unlocked.payment_status = "PAID"
            session.add(case_unlocked)
            session.commit()
            audits_created += 1

    return {"ncm_rules_inserted": ncms_inserted, "demo_audits_created": audits_created}
