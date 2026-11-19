"""Serviço de criação, persistência, consulta Paywall e cálculo de achados NCM."""

from __future__ import annotations

import re
import secrets
from decimal import Decimal, ROUND_HALF_UP, localcontext

from sqlmodel import Session, select

from app.config import get_settings
from app.models.entities import (
    AccountingTenant,
    AuditCase,
    AuditedInvoice,
    AuditedSaleItem,
    CompetencySummary,
)
from app.modules.simples_recovery_engine.calculator import run_simples_audit_calculation
from app.modules.tax_knowledge_base.anexo1_tables import calculate_anexo1_effective_rates
from app.modules.tax_knowledge_base.monofasico_catalog import classify_ncm, format_ncm
from app.modules.xml_batch_ingestor.nfe_nfce_parser import parse_xml_batch
from app.modules.xml_batch_ingestor.zip_guard import ZipSecurityError, extract_xml_files_from_zip
from app.schemas.api import (
    CompetencySummaryResponse,
    LockedNcmFindingPreview,
    PublicAuditResponse,
    UnlockedNcmFinding,
)


def is_audit_paid(audit_case: AuditCase, tenant: AccountingTenant | None = None) -> bool:
    """Return True if dossier is paid/unlocked individually or via tenant PAID plan."""
    if audit_case.payment_status == "PAID" or audit_case.is_unlocked:
        return True
    if tenant is not None and tenant.plan_status == "PAID":
        return True
    return False


def _round_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def normalize_cnpj(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) != 14:
        raise ValueError("CNPJ inválido: informe exatamente 14 dígitos numéricos.")
    return digits


def ingest_and_persist_audit(
    *,
    session: Session,
    company_name: str,
    cnpj: str,
    rbt12_cents: int,
    already_segregated_pis_cofins: bool,
    already_segregated_icms_st: bool,
    xml_entries: list[tuple[str, bytes]],
    source_label: str = "upload",
    is_unlocked: bool = False,
    public_token: str | None = None,
    tenant_id: int | None = None,
    white_label_firm_name: str | None = None,
    white_label_firm_cnpj: str | None = None,
) -> AuditCase:
    """Parse XML entries, run Simples Nacional Anexo I audit, and persist all entities."""
    settings = get_settings()
    clean_name = (company_name or "").strip()
    if not clean_name:
        raise ValueError("Razão social da empresa é obrigatória.")
    clean_cnpj = normalize_cnpj(cnpj)
    batch = parse_xml_batch(xml_entries)
    if not batch.invoices:
        raise ValueError(
            "Nenhuma NF-e (55) ou NFC-e (65) autorizada e não cancelada foi encontrada no lote enviado."
        )

    calc = run_simples_audit_calculation(
        batch=batch,
        rbt12_cents=rbt12_cents,
        already_segregated_pis_cofins=already_segregated_pis_cofins,
        already_segregated_icms_st=already_segregated_icms_st,
        reference_competency=settings.REFERENCE_COMPETENCY,
    )

    token = public_token or f"aud_{secrets.token_urlsafe(12)}"
    audit_case = AuditCase(
        tenant_id=tenant_id,
        public_token=token,
        company_name=clean_name,
        cnpj=clean_cnpj,
        rbt12_cents=rbt12_cents,
        anexo_bracket=calc.rates.bracket,
        nominal_rate_bps=calc.rates.nominal_rate_bps,
        effective_rate_bps=calc.rates.effective_rate_bps,
        effective_rate_str=calc.rates.effective_rate_percent_str,
        pis_share_bps=calc.rates.pis_share_bps,
        cofins_share_bps=calc.rates.cofins_share_bps,
        icms_share_bps=calc.rates.icms_share_bps,
        already_segregated_pis_cofins=already_segregated_pis_cofins,
        already_segregated_icms_st=already_segregated_icms_st,
        total_commercial_revenue_cents=calc.total_commercial_revenue_cents,
        total_das_original_cents=calc.total_das_original_cents,
        total_das_rectified_cents=calc.total_das_rectified_cents,
        pis_recoverable_cents=calc.pis_recoverable_cents,
        cofins_recoverable_cents=calc.cofins_recoverable_cents,
        icms_st_recoverable_cents=calc.icms_st_recoverable_cents,
        total_principal_cents=calc.total_principal_cents,
        total_selic_cents=calc.total_selic_cents,
        total_recoverable_cents=calc.total_recoverable_cents,
        invoices_processed=calc.invoices_processed,
        items_processed=calc.items_processed,
        cancelled_ignored_count=calc.cancelled_ignored_count,
        duplicate_ignored_count=calc.duplicate_ignored_count,
        non_commercial_items_ignored_count=calc.non_commercial_items_ignored_count,
        unlock_price_cents=settings.UNLOCK_PRICE_CENTS,
        is_unlocked=is_unlocked,
        payment_status="PAID" if is_unlocked else "LOCKED",
        payment_provider="DEMO" if is_unlocked else None,
        white_label_firm_name=white_label_firm_name,
        white_label_firm_cnpj=white_label_firm_cnpj,
        unlock_channel="DEMO_PRE_UNLOCKED" if is_unlocked else None,
        source_label=source_label,
    )
    session.add(audit_case)
    session.flush()

    for comp in calc.competencies:
        session.add(
            CompetencySummary(
                audit_case_id=audit_case.id,  # type: ignore[arg-type]
                competency=comp.competency,
                revenue_normal_cents=comp.revenue_normal_cents,
                revenue_mono_only_cents=comp.revenue_mono_only_cents,
                revenue_st_only_cents=comp.revenue_st_only_cents,
                revenue_mono_and_st_cents=comp.revenue_mono_and_st_cents,
                total_commercial_revenue_cents=comp.total_commercial_revenue_cents,
                monofasico_eligible_base_cents=comp.monofasico_eligible_base_cents,
                icms_st_eligible_base_cents=comp.icms_st_eligible_base_cents,
                das_original_cents=comp.das_original_cents,
                das_rectified_cents=comp.das_rectified_cents,
                pis_recoverable_cents=comp.pis_recoverable_cents,
                cofins_recoverable_cents=comp.cofins_recoverable_cents,
                icms_st_recoverable_cents=comp.icms_st_recoverable_cents,
                principal_recoverable_cents=comp.principal_recoverable_cents,
                selic_factor_bps=comp.selic_factor_bps,
                selic_interest_cents=comp.selic_interest_cents,
                total_updated_cents=comp.total_updated_cents,
                invoices_count=comp.invoices_count,
                items_count=comp.items_count,
            )
        )

    invoice_id_by_key: dict[str, int] = {}
    for inv in batch.invoices:
        inv_row = AuditedInvoice(
            audit_case_id=audit_case.id,  # type: ignore[arg-type]
            access_key=inv.access_key,
            model=inv.model,
            invoice_number=inv.invoice_number,
            series=inv.series,
            issue_date=inv.issue_date,
            competency=inv.competency,
            total_vnf_cents=inv.total_vnf_cents,
            commercial_revenue_cents=inv.commercial_revenue_cents,
        )
        session.add(inv_row)
        session.flush()
        invoice_id_by_key[inv.access_key] = inv_row.id  # type: ignore[assignment]

    for item in calc.audited_items:
        session.add(
            AuditedSaleItem(
                audit_case_id=audit_case.id,  # type: ignore[arg-type]
                audited_invoice_id=invoice_id_by_key[item.access_key],
                access_key=item.access_key,
                invoice_number=item.invoice_number,
                issue_date=item.issue_date,
                competency=item.competency,
                item_number=item.item_number,
                product_code=item.product_code,
                product_description=item.product_description,
                ncm=item.ncm,
                cfop=item.cfop,
                csosn=item.csosn,
                cst_icms=item.cst_icms,
                net_revenue_cents=item.net_revenue_cents,
                is_monofasico=item.raw_is_monofasico,
                is_icms_st=item.raw_is_icms_st,
                is_monofasico_eligible=item.is_monofasico_eligible,
                is_icms_st_eligible=item.is_icms_st_eligible,
                pgdas_bucket=item.pgdas_bucket,
                sector=item.sector,
                legal_basis=item.legal_basis,
                estimated_pis_cents=item.estimated_pis_cents,
                estimated_cofins_cents=item.estimated_cofins_cents,
                estimated_icms_st_cents=item.estimated_icms_st_cents,
                estimated_total_credit_cents=item.estimated_total_credit_cents,
            )
        )

    session.commit()
    session.refresh(audit_case)
    return audit_case


def extract_uploaded_xml_entries(
    file_payloads: list[tuple[str, bytes]],
) -> list[tuple[str, bytes]]:
    """Convert uploaded .zip or .xml files into validated (filename, xml_bytes) pairs with batch caps."""
    settings = get_settings()
    max_files = settings.MAX_ZIP_FILES
    max_total_bytes = settings.MAX_ZIP_UNCOMPRESSED_MB * 1024 * 1024

    entries: list[tuple[str, bytes]] = []
    total_bytes = 0
    for filename, data in file_payloads:
        lower = (filename or "").lower()
        if lower.endswith(".zip"):
            zip_entries = extract_xml_files_from_zip(
                data,
                max_files=max_files,
                max_uncompressed_mb=settings.MAX_ZIP_UNCOMPRESSED_MB,
            )
            for zname, zbytes in zip_entries:
                total_bytes += len(zbytes)
                if len(entries) + 1 > max_files or total_bytes > max_total_bytes:
                    raise ZipSecurityError(
                        f"Volume agregado do lote excede limite de {max_files} arquivos ou {settings.MAX_ZIP_UNCOMPRESSED_MB} MB."
                    )
                entries.append((zname, zbytes))
        elif lower.endswith(".xml"):
            total_bytes += len(data)
            if len(entries) + 1 > max_files or total_bytes > max_total_bytes:
                raise ZipSecurityError(
                    f"Lote de XMLs excede limite de segurança de {max_files} arquivos ou {settings.MAX_ZIP_UNCOMPRESSED_MB} MB."
                )
            entries.append((filename, data))
    return entries


def compute_ncm_findings_for_case(
    *,
    audit_case: AuditCase,
    items: list[AuditedSaleItem],
) -> list[UnlockedNcmFinding]:
    """Recompute exact NCM finding groups from persisted AuditedSaleItem rows."""
    rates = calculate_anexo1_effective_rates(audit_case.rbt12_cents)
    grouped: dict[str, dict[str, object]] = {}

    for item in items:
        if not (item.is_monofasico_eligible or item.is_icms_st_eligible):
            continue
        entry = grouped.get(item.ncm)
        if entry is None:
            classified = classify_ncm(item.ncm)
            entry = {
                "ncm_code": item.ncm,
                "formatted_ncm": format_ncm(item.ncm),
                "sector": classified.sector if item.is_monofasico else "ICMS_ST",
                "sector_label": (
                    classified.sector_label
                    if item.is_monofasico
                    else "Substituição Tributária ICMS-ST"
                ),
                "legal_basis": item.legal_basis,
                "product_sample": item.product_description,
                "items_count": 0,
                "audited_revenue_cents": 0,
                "mono_base_cents": 0,
                "st_base_cents": 0,
                "monofasico_eligible": item.is_monofasico_eligible,
                "icms_st_eligible": item.is_icms_st_eligible,
            }
            grouped[item.ncm] = entry

        entry["items_count"] = int(entry["items_count"]) + 1
        entry["audited_revenue_cents"] = int(entry["audited_revenue_cents"]) + item.net_revenue_cents
        if item.is_monofasico_eligible:
            entry["mono_base_cents"] = int(entry["mono_base_cents"]) + item.net_revenue_cents
            entry["monofasico_eligible"] = True
        if item.is_icms_st_eligible:
            entry["st_base_cents"] = int(entry["st_base_cents"]) + item.net_revenue_cents
            entry["icms_st_eligible"] = True

    findings: list[UnlockedNcmFinding] = []
    with localcontext() as ctx:
        ctx.prec = 28
        for entry in grouped.values():
            mono_base = int(entry["mono_base_cents"])
            st_base = int(entry["st_base_cents"])
            pis_c = _round_cents(Decimal(mono_base) * rates.tau_pis)
            cofins_c = _round_cents(Decimal(mono_base) * rates.tau_cofins)
            icms_c = _round_cents(Decimal(st_base) * rates.tau_icms)
            total_c = pis_c + cofins_c + icms_c
            if total_c <= 0:
                continue
            findings.append(
                UnlockedNcmFinding(
                    ncm_code=str(entry["ncm_code"]),
                    formatted_ncm=str(entry["formatted_ncm"]),
                    sector=str(entry["sector"]),
                    sector_label=str(entry["sector_label"]),
                    legal_basis=str(entry["legal_basis"]),
                    product_sample=str(entry["product_sample"]),
                    items_count=int(entry["items_count"]),
                    audited_revenue_cents=int(entry["audited_revenue_cents"]),
                    monofasico_eligible=bool(entry["monofasico_eligible"]),
                    icms_st_eligible=bool(entry["icms_st_eligible"]),
                    pis_recoverable_cents=pis_c,
                    cofins_recoverable_cents=cofins_c,
                    icms_st_recoverable_cents=icms_c,
                    total_credit_cents=total_c,
                )
            )

    findings.sort(key=lambda f: (-f.total_credit_cents, f.ncm_code))
    return findings


def build_public_audit_response(session: Session, audit_case: AuditCase) -> PublicAuditResponse:
    """Build server-side Paywall response: full KPIs + max 2 NCM findings when locked."""
    tenant = (
        session.get(AccountingTenant, audit_case.tenant_id)
        if audit_case.tenant_id is not None
        else None
    )
    paid = is_audit_paid(audit_case, tenant)

    competency_rows = list(
        session.exec(
            select(CompetencySummary)
            .where(CompetencySummary.audit_case_id == audit_case.id)
            .order_by(CompetencySummary.competency)
        ).all()
    )
    item_rows = list(
        session.exec(
            select(AuditedSaleItem).where(AuditedSaleItem.audit_case_id == audit_case.id)
        ).all()
    )
    all_findings = compute_ncm_findings_for_case(audit_case=audit_case, items=item_rows)

    if paid:
        sample_unlocked = all_findings
        locked_preview: list[LockedNcmFindingPreview] = []
        competencies = [
            CompetencySummaryResponse.model_validate(row, from_attributes=True)
            for row in competency_rows
        ]
        locked_competencies_count = 0
    else:
        sample_unlocked = all_findings[:2]
        locked_slice = all_findings[2:]
        locked_preview = [
            LockedNcmFindingPreview(
                ncm_code="****.**.**",
                formatted_ncm="****.**.**",
                sector_hint=f.sector_label,
                product_sample="[DESBLOQUEIE O DOSSIÊ PARA VER ESTE ITEM]",
                items_count=f.items_count,
                is_locked=True,
            )
            for f in locked_slice
        ]
        competencies = []
        locked_competencies_count = len(competency_rows)

    effective_wl_name = audit_case.white_label_firm_name or (tenant.firm_name if tenant else None)
    effective_wl_cnpj = audit_case.white_label_firm_cnpj or (tenant.firm_cnpj if tenant else None)

    return PublicAuditResponse(
        public_token=audit_case.public_token,
        company_name=audit_case.company_name,
        cnpj=audit_case.cnpj,
        rbt12_cents=audit_case.rbt12_cents,
        anexo_bracket=audit_case.anexo_bracket,
        nominal_rate_bps=audit_case.nominal_rate_bps,
        effective_rate_bps=audit_case.effective_rate_bps,
        effective_rate_str=audit_case.effective_rate_str,
        pis_share_bps=audit_case.pis_share_bps,
        cofins_share_bps=audit_case.cofins_share_bps,
        icms_share_bps=audit_case.icms_share_bps,
        already_segregated_pis_cofins=audit_case.already_segregated_pis_cofins,
        already_segregated_icms_st=audit_case.already_segregated_icms_st,
        total_commercial_revenue_cents=audit_case.total_commercial_revenue_cents,
        total_das_original_cents=audit_case.total_das_original_cents,
        total_das_rectified_cents=audit_case.total_das_rectified_cents,
        pis_recoverable_cents=audit_case.pis_recoverable_cents,
        cofins_recoverable_cents=audit_case.cofins_recoverable_cents,
        icms_st_recoverable_cents=audit_case.icms_st_recoverable_cents,
        total_principal_cents=audit_case.total_principal_cents,
        total_selic_cents=audit_case.total_selic_cents,
        total_recoverable_cents=audit_case.total_recoverable_cents,
        invoices_processed=audit_case.invoices_processed,
        items_processed=audit_case.items_processed,
        cancelled_ignored_count=audit_case.cancelled_ignored_count,
        duplicate_ignored_count=audit_case.duplicate_ignored_count,
        non_commercial_items_ignored_count=audit_case.non_commercial_items_ignored_count,
        is_unlocked=paid,
        payment_status="PAID" if paid else audit_case.payment_status,
        payment_provider=audit_case.payment_provider,
        external_charge_id=audit_case.external_charge_id,
        pix_copy_paste=audit_case.pix_copy_paste if not paid else None,
        pix_qr_base64=audit_case.pix_qr_base64 if not paid else None,
        white_label_firm_name=effective_wl_name,
        white_label_firm_cnpj=effective_wl_cnpj,
        unlock_price_cents=audit_case.unlock_price_cents,
        unlocked_at=audit_case.unlocked_at,
        created_at=audit_case.created_at,
        sample_unlocked_findings=sample_unlocked,
        locked_findings_preview=locked_preview,
        total_findings_count=len(all_findings),
        locked_findings_count=len(locked_preview),
        competencies=competencies,
        locked_competencies_count=locked_competencies_count,
    )
