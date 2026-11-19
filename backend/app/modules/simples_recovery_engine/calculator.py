"""Motor determinístico de cálculo de recuperação PGDAS-D (Simples Nacional Anexo I)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Literal

from app.modules.tax_knowledge_base.anexo1_tables import (
    EffectiveRateResult,
    calculate_anexo1_effective_rates,
)
from app.modules.tax_knowledge_base.monofasico_catalog import classify_ncm, format_ncm
from app.modules.tax_knowledge_base.selic_rates import calculate_selic_factor
from app.modules.xml_batch_ingestor.nfe_nfce_parser import (
    ICMS_ST_RETAIL_CFOPS,
    BatchParseResult,
)

PgdasBucket = Literal["NORMAL", "MONO_ONLY", "ST_ONLY", "MONO_AND_ST"]


def _round_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class AuditedItemCalculation:
    """Item comercial auditado com classificação fiscal e segregação PGDAS-D."""

    access_key: str
    invoice_number: str
    issue_date: str
    competency: str
    item_number: int
    product_code: str
    product_description: str
    ncm: str
    formatted_ncm: str
    cfop: str
    csosn: str
    cst_icms: str
    net_revenue_cents: int
    raw_is_monofasico: bool
    raw_is_icms_st: bool
    is_monofasico_eligible: bool
    is_icms_st_eligible: bool
    pgdas_bucket: PgdasBucket
    sector: str
    legal_basis: str
    estimated_pis_cents: int
    estimated_cofins_cents: int
    estimated_icms_st_cents: int
    estimated_total_credit_cents: int


@dataclass(frozen=True)
class CompetencyCalculation:
    """Apuração fechada por competência mensal (AAAA-MM) pronta para PGDAS-D."""

    competency: str
    revenue_normal_cents: int
    revenue_mono_only_cents: int
    revenue_st_only_cents: int
    revenue_mono_and_st_cents: int
    total_commercial_revenue_cents: int
    monofasico_eligible_base_cents: int
    icms_st_eligible_base_cents: int
    das_original_cents: int
    das_rectified_cents: int
    pis_recoverable_cents: int
    cofins_recoverable_cents: int
    icms_st_recoverable_cents: int
    principal_recoverable_cents: int
    selic_factor_bps: int
    selic_interest_cents: int
    total_updated_cents: int
    invoices_count: int
    items_count: int


@dataclass(frozen=True)
class NcmFindingCalculation:
    """Consolidação de créditos recuperáveis por código NCM."""

    ncm_code: str
    formatted_ncm: str
    sector: str
    sector_label: str
    legal_basis: str
    product_sample: str
    items_count: int
    audited_revenue_cents: int
    monofasico_eligible: bool
    icms_st_eligible: bool
    pis_recoverable_cents: int
    cofins_recoverable_cents: int
    icms_st_recoverable_cents: int
    total_credit_cents: int


@dataclass(frozen=True)
class AuditCalculationResult:
    """Resultado integral determinístico da auditoria fiscal do lote."""

    rates: EffectiveRateResult
    competencies: tuple[CompetencyCalculation, ...]
    ncm_findings: tuple[NcmFindingCalculation, ...]
    audited_items: tuple[AuditedItemCalculation, ...]
    total_commercial_revenue_cents: int
    total_das_original_cents: int
    total_das_rectified_cents: int
    pis_recoverable_cents: int
    cofins_recoverable_cents: int
    icms_st_recoverable_cents: int
    total_principal_cents: int
    total_selic_cents: int
    total_recoverable_cents: int
    invoices_processed: int
    items_processed: int
    cancelled_ignored_count: int
    duplicate_ignored_count: int
    non_commercial_items_ignored_count: int


def _determine_pgdas_bucket(is_mono: bool, is_st: bool) -> PgdasBucket:
    if is_mono and is_st:
        return "MONO_AND_ST"
    if is_mono:
        return "MONO_ONLY"
    if is_st:
        return "ST_ONLY"
    return "NORMAL"


def run_simples_audit_calculation(
    *,
    batch: BatchParseResult,
    rbt12_cents: int,
    already_segregated_pis_cofins: bool = False,
    already_segregated_icms_st: bool = False,
    reference_competency: str = "2026-11",
) -> AuditCalculationResult:
    """Run deterministic Simples Nacional Anexo I recovery calculation across a parsed XML batch."""
    rates = calculate_anexo1_effective_rates(rbt12_cents)

    comp_invoices: dict[str, int] = defaultdict(int)
    comp_items_count: dict[str, int] = defaultdict(int)
    comp_buckets: dict[str, dict[PgdasBucket, int]] = defaultdict(
        lambda: {"NORMAL": 0, "MONO_ONLY": 0, "ST_ONLY": 0, "MONO_AND_ST": 0}
    )
    comp_mono_elig_base: dict[str, int] = defaultdict(int)
    comp_st_elig_base: dict[str, int] = defaultdict(int)

    ncm_acc: dict[str, dict[str, object]] = {}
    audited_items: list[AuditedItemCalculation] = []

    with localcontext() as ctx:
        ctx.prec = 28

        for inv in batch.invoices:
            comp_invoices[inv.competency] += 1
            for item in inv.items:
                ncm_res = classify_ncm(item.ncm)
                raw_is_mono = ncm_res.is_monofasico
                raw_is_st = (
                    (
                        item.cfop in ICMS_ST_RETAIL_CFOPS
                        or item.csosn == "500"
                        or item.cst_icms == "60"
                    )
                    and rates.bracket <= 5
                )

                is_mono_elig = raw_is_mono and (not already_segregated_pis_cofins)
                is_st_elig = raw_is_st and (not already_segregated_icms_st) and (rates.bracket <= 5)

                bucket = _determine_pgdas_bucket(raw_is_mono, raw_is_st)
                comp_items_count[inv.competency] += 1
                comp_buckets[inv.competency][bucket] += item.net_revenue_cents

                if is_mono_elig:
                    comp_mono_elig_base[inv.competency] += item.net_revenue_cents
                if is_st_elig:
                    comp_st_elig_base[inv.competency] += item.net_revenue_cents

                rev_dec = Decimal(item.net_revenue_cents)
                est_pis = _round_cents(rev_dec * rates.tau_pis) if is_mono_elig else 0
                est_cofins = _round_cents(rev_dec * rates.tau_cofins) if is_mono_elig else 0
                est_icms = _round_cents(rev_dec * rates.tau_icms) if is_st_elig else 0
                est_total = est_pis + est_cofins + est_icms

                legal_parts: list[str] = []
                if is_mono_elig:
                    legal_parts.append(ncm_res.legal_basis)
                if is_st_elig:
                    legal_parts.append("LC 123/2006, art. 18, § 4º-A, I (ICMS-ST)")
                legal_basis = " | ".join(legal_parts) if legal_parts else ncm_res.legal_basis

                audited_items.append(
                    AuditedItemCalculation(
                        access_key=inv.access_key,
                        invoice_number=inv.invoice_number,
                        issue_date=inv.issue_date,
                        competency=inv.competency,
                        item_number=item.item_number,
                        product_code=item.product_code,
                        product_description=item.product_description,
                        ncm=ncm_res.ncm_code or item.ncm,
                        formatted_ncm=format_ncm(ncm_res.ncm_code or item.ncm),
                        cfop=item.cfop,
                        csosn=item.csosn,
                        cst_icms=item.cst_icms,
                        net_revenue_cents=item.net_revenue_cents,
                        raw_is_monofasico=raw_is_mono,
                        raw_is_icms_st=raw_is_st,
                        is_monofasico_eligible=is_mono_elig,
                        is_icms_st_eligible=is_st_elig,
                        pgdas_bucket=bucket,
                        sector=ncm_res.sector_label if raw_is_mono else ("ICMS-ST (Substituição Tributária)" if raw_is_st else "Tributação Normal"),
                        legal_basis=legal_basis,
                        estimated_pis_cents=est_pis,
                        estimated_cofins_cents=est_cofins,
                        estimated_icms_st_cents=est_icms,
                        estimated_total_credit_cents=est_total,
                    )
                )

                if is_mono_elig or is_st_elig:
                    ncm_key = ncm_res.ncm_code or item.ncm
                    entry = ncm_acc.get(ncm_key)
                    if entry is None:
                        entry = {
                            "ncm_code": ncm_key,
                            "formatted_ncm": format_ncm(ncm_key),
                            "sector": ncm_res.sector if raw_is_mono else "ICMS_ST",
                            "sector_label": (
                                ncm_res.sector_label
                                if raw_is_mono
                                else "Substituição Tributária ICMS-ST"
                            ),
                            "legal_basis": legal_basis,
                            "product_sample": item.product_description,
                            "items_count": 0,
                            "audited_revenue_cents": 0,
                            "mono_base_cents": 0,
                            "st_base_cents": 0,
                            "monofasico_eligible": is_mono_elig,
                            "icms_st_eligible": is_st_elig,
                        }
                        ncm_acc[ncm_key] = entry
                    entry["items_count"] = int(entry["items_count"]) + 1
                    entry["audited_revenue_cents"] = int(entry["audited_revenue_cents"]) + item.net_revenue_cents
                    if is_mono_elig:
                        entry["mono_base_cents"] = int(entry["mono_base_cents"]) + item.net_revenue_cents
                        entry["monofasico_eligible"] = True
                    if is_st_elig:
                        entry["st_base_cents"] = int(entry["st_base_cents"]) + item.net_revenue_cents
                        entry["icms_st_eligible"] = True

        competencies: list[CompetencyCalculation] = []
        total_commercial_revenue_cents = 0
        total_das_original_cents = 0
        total_das_rectified_cents = 0
        total_pis_cents = 0
        total_cofins_cents = 0
        total_icms_st_cents = 0
        total_principal_cents = 0
        total_selic_cents = 0
        total_recoverable_cents = 0

        for comp in sorted(comp_buckets.keys()):
            buckets = comp_buckets[comp]
            rev_normal = buckets["NORMAL"]
            rev_mono_only = buckets["MONO_ONLY"]
            rev_st_only = buckets["ST_ONLY"]
            rev_mono_st = buckets["MONO_AND_ST"]
            total_rev = rev_normal + rev_mono_only + rev_st_only + rev_mono_st

            mono_base = comp_mono_elig_base[comp]
            st_base = comp_st_elig_base[comp]

            c_pis = _round_cents(Decimal(mono_base) * rates.tau_pis)
            c_cofins = _round_cents(Decimal(mono_base) * rates.tau_cofins)
            c_icms_st = _round_cents(Decimal(st_base) * rates.tau_icms)
            c_principal = c_pis + c_cofins + c_icms_st

            # DAS pago considerando o cenário declarado pelo usuário antes da retificação
            assumed_unseg_pis = Decimal(total_rev if not already_segregated_pis_cofins else (rev_normal + rev_st_only))
            assumed_unseg_icms = Decimal(total_rev if not already_segregated_icms_st else (rev_normal + rev_mono_only))
            das_base_other = _round_cents(
                Decimal(total_rev) * rates.effective_rate * (Decimal("1") - rates.pis_share - rates.cofins_share - rates.icms_share)
            )
            das_orig_pis_cofins = _round_cents(assumed_unseg_pis * (rates.tau_pis + rates.tau_cofins))
            das_orig_icms = _round_cents(assumed_unseg_icms * rates.tau_icms)
            das_original = das_base_other + das_orig_pis_cofins + das_orig_icms
            das_rectified = max(0, das_original - c_principal)

            selic_factor = calculate_selic_factor(comp, reference_competency=reference_competency)
            selic_bps = int((selic_factor * Decimal("10000")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            j_selic = _round_cents(Decimal(c_principal) * selic_factor)
            c_updated = c_principal + j_selic

            competencies.append(
                CompetencyCalculation(
                    competency=comp,
                    revenue_normal_cents=rev_normal,
                    revenue_mono_only_cents=rev_mono_only,
                    revenue_st_only_cents=rev_st_only,
                    revenue_mono_and_st_cents=rev_mono_st,
                    total_commercial_revenue_cents=total_rev,
                    monofasico_eligible_base_cents=mono_base,
                    icms_st_eligible_base_cents=st_base,
                    das_original_cents=das_original,
                    das_rectified_cents=das_rectified,
                    pis_recoverable_cents=c_pis,
                    cofins_recoverable_cents=c_cofins,
                    icms_st_recoverable_cents=c_icms_st,
                    principal_recoverable_cents=c_principal,
                    selic_factor_bps=selic_bps,
                    selic_interest_cents=j_selic,
                    total_updated_cents=c_updated,
                    invoices_count=comp_invoices[comp],
                    items_count=comp_items_count[comp],
                )
            )

            total_commercial_revenue_cents += total_rev
            total_das_original_cents += das_original
            total_das_rectified_cents += das_rectified
            total_pis_cents += c_pis
            total_cofins_cents += c_cofins
            total_icms_st_cents += c_icms_st
            total_principal_cents += c_principal
            total_selic_cents += j_selic
            total_recoverable_cents += c_updated

        ncm_findings: list[NcmFindingCalculation] = []
        for entry in ncm_acc.values():
            mono_base_ncm = int(entry["mono_base_cents"])
            st_base_ncm = int(entry["st_base_cents"])
            pis_ncm = _round_cents(Decimal(mono_base_ncm) * rates.tau_pis)
            cofins_ncm = _round_cents(Decimal(mono_base_ncm) * rates.tau_cofins)
            icms_ncm = _round_cents(Decimal(st_base_ncm) * rates.tau_icms)
            total_ncm = pis_ncm + cofins_ncm + icms_ncm
            if total_ncm <= 0:
                continue
            ncm_findings.append(
                NcmFindingCalculation(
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
                    pis_recoverable_cents=pis_ncm,
                    cofins_recoverable_cents=cofins_ncm,
                    icms_st_recoverable_cents=icms_ncm,
                    total_credit_cents=total_ncm,
                )
            )

        ncm_findings.sort(key=lambda item: (-item.total_credit_cents, item.ncm_code))

    return AuditCalculationResult(
        rates=rates,
        competencies=tuple(competencies),
        ncm_findings=tuple(ncm_findings),
        audited_items=tuple(audited_items),
        total_commercial_revenue_cents=total_commercial_revenue_cents,
        total_das_original_cents=total_das_original_cents,
        total_das_rectified_cents=total_das_rectified_cents,
        pis_recoverable_cents=total_pis_cents,
        cofins_recoverable_cents=total_cofins_cents,
        icms_st_recoverable_cents=total_icms_st_cents,
        total_principal_cents=total_principal_cents,
        total_selic_cents=total_selic_cents,
        total_recoverable_cents=total_recoverable_cents,
        invoices_processed=len(batch.invoices),
        items_processed=len(audited_items),
        cancelled_ignored_count=batch.cancelled_ignored_count,
        duplicate_ignored_count=batch.duplicate_ignored_count,
        non_commercial_items_ignored_count=batch.non_commercial_items_ignored_count,
    )
