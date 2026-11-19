"""Exportador oficial da Planilha de Retificação PGDAS-D (.XLSX via openpyxl)."""

from __future__ import annotations

import io
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.models.entities import AuditCase, AuditedSaleItem, CompetencySummary
from app.modules.tax_knowledge_base.anexo1_tables import calculate_anexo1_effective_rates
from app.modules.tax_knowledge_base.monofasico_catalog import classify_ncm, format_ncm

BRL_FORMAT = 'R$ #,##0.00'
PCT_FORMAT = '0.00%'

HEADER_FILL = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
TOTAL_FILL = PatternFill(start_color="ECFDF5", end_color="ECFDF5", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(color="0F172A", bold=True, size=13)
SUBTITLE_FONT = Font(color="334155", italic=True, size=10)
TOTAL_FONT = Font(color="065F46", bold=True, size=10)
DATA_FONT = Font(color="0F172A", size=10)
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def _cents_to_decimal(cents: int) -> Decimal:
    return Decimal(cents) / Decimal("100")


def _bps_to_decimal_ratio(bps: int) -> Decimal:
    return Decimal(bps) / Decimal("10000")


def _format_competency_br(comp: str) -> str:
    if len(comp) == 7 and "-" in comp:
        year, month = comp.split("-", 1)
        return f"{month}/{year}"
    return comp


def _format_cnpj(cnpj: str) -> str:
    d = "".join(ch for ch in cnpj if ch.isdigit()).zfill(14)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}"


def _auto_fit_columns(ws, min_width: int = 12, max_width: int = 44) -> None:
    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = 0
        for cell in col_cells:
            if cell.row <= 2:
                continue
            val_str = str(cell.value or "")
            max_len = max(max_len, len(val_str))
        ws.column_dimensions[get_column_letter(col_idx)].width = max(
            min_width, min(max_width, max_len + 4)
        )


def _round_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def generate_pgdas_xlsx(
    *,
    audit_case: AuditCase,
    competencies: Sequence[CompetencySummary],
    items: Sequence[AuditedSaleItem],
    accounting_firm_name: str | None = None,
    accounting_firm_cnpj: str | None = None,
) -> bytes:
    """Generate official 3-sheet XLSX rectification workbook for PGDAS-D."""
    wb = Workbook()

    # =========================================================================
    # ABA 1: Quadro_Retificacao_PGDAS
    # =========================================================================
    ws1 = wb.active
    ws1.title = "Quadro_Retificacao_PGDAS"
    ws1.views.sheetView[0].showGridLines = True

    firm_label = (
        f" | Escritório: {accounting_firm_name} (CNPJ {_format_cnpj(accounting_firm_cnpj)})"
        if accounting_firm_name and accounting_firm_cnpj
        else (f" | Escritório: {accounting_firm_name}" if accounting_firm_name else "")
    )
    ws1["A1"] = f"QUADRO OFICIAL DE RETIFICAÇÃO PGDAS-D — {audit_case.company_name}"
    ws1["A1"].font = TITLE_FONT
    ws1["A2"] = (
        f"CNPJ: {_format_cnpj(audit_case.cnpj)} | Anexo I Faixa {audit_case.anexo_bracket} | "
        f"Alíquota Efetiva: {audit_case.effective_rate_str} | Regra: 100% Segregação Mensal{firm_label}"
    )
    ws1["A2"].font = SUBTITLE_FONT

    headers_1 = [
        "Competência (MM/AAAA)",
        "1. Receita Normal (Sem Monofásico e Sem ICMS-ST)",
        "2. Receita Com PIS/COFINS Monofásico e Sem ICMS-ST",
        "3. Receita Sem Monofásico e Com ICMS-ST",
        "4. Receita Combinada (Com Monofásico E Com ICMS-ST)",
        "Faturamento Comercial Total (Soma dos 4 Baldes)",
        "DAS Original Estimado (R$)",
        "DAS Retificado Correto (R$)",
        "Principal a Restituir (R$)",
        "SELIC Acumulada (%)",
        "Correção SELIC (R$)",
        "Total Atualizado a Restituir (R$)",
    ]
    header_row_1 = 4
    for col_idx, text in enumerate(headers_1, start=1):
        cell = ws1.cell(row=header_row_1, column=col_idx, value=text)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws1.row_dimensions[header_row_1].height = 34

    tot_normal = 0
    tot_mono_only = 0
    tot_st_only = 0
    tot_mono_st = 0
    tot_rev = 0
    tot_das_orig = 0
    tot_das_rect = 0
    tot_principal = 0
    tot_selic = 0
    tot_updated = 0

    for idx, comp in enumerate(sorted(competencies, key=lambda c: c.competency), start=5):
        tot_normal += comp.revenue_normal_cents
        tot_mono_only += comp.revenue_mono_only_cents
        tot_st_only += comp.revenue_st_only_cents
        tot_mono_st += comp.revenue_mono_and_st_cents
        tot_rev += comp.total_commercial_revenue_cents
        tot_das_orig += comp.das_original_cents
        tot_das_rect += comp.das_rectified_cents
        tot_principal += comp.principal_recoverable_cents
        tot_selic += comp.selic_interest_cents
        tot_updated += comp.total_updated_cents

        row_vals = [
            _format_competency_br(comp.competency),
            _cents_to_decimal(comp.revenue_normal_cents),
            _cents_to_decimal(comp.revenue_mono_only_cents),
            _cents_to_decimal(comp.revenue_st_only_cents),
            _cents_to_decimal(comp.revenue_mono_and_st_cents),
            _cents_to_decimal(comp.total_commercial_revenue_cents),
            _cents_to_decimal(comp.das_original_cents),
            _cents_to_decimal(comp.das_rectified_cents),
            _cents_to_decimal(comp.principal_recoverable_cents),
            _bps_to_decimal_ratio(comp.selic_factor_bps),
            _cents_to_decimal(comp.selic_interest_cents),
            _cents_to_decimal(comp.total_updated_cents),
        ]
        for col_idx, val in enumerate(row_vals, start=1):
            cell = ws1.cell(row=idx, column=col_idx, value=val)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
            if col_idx == 1:
                cell.alignment = Alignment(horizontal="center")
            elif col_idx == 10:
                cell.number_format = PCT_FORMAT
            else:
                cell.number_format = BRL_FORMAT

    total_row_1 = 5 + len(competencies)
    total_vals_1 = [
        "TOTAL GERAL",
        _cents_to_decimal(tot_normal),
        _cents_to_decimal(tot_mono_only),
        _cents_to_decimal(tot_st_only),
        _cents_to_decimal(tot_mono_st),
        _cents_to_decimal(tot_rev),
        _cents_to_decimal(tot_das_orig),
        _cents_to_decimal(tot_das_rect),
        _cents_to_decimal(tot_principal),
        "",
        _cents_to_decimal(tot_selic),
        _cents_to_decimal(tot_updated),
    ]
    for col_idx, val in enumerate(total_vals_1, start=1):
        cell = ws1.cell(row=total_row_1, column=col_idx, value=val)
        cell.fill = TOTAL_FILL
        cell.font = TOTAL_FONT
        cell.border = THIN_BORDER
        if col_idx == 1:
            cell.alignment = Alignment(horizontal="center")
        elif col_idx not in (1, 10):
            cell.number_format = BRL_FORMAT

    ws1.freeze_panes = "A5"
    _auto_fit_columns(ws1, min_width=16, max_width=32)

    # =========================================================================
    # ABA 2: Memoria_Por_NCM
    # =========================================================================
    ws2 = wb.create_sheet(title="Memoria_Por_NCM")
    ws2["A1"] = "MEMÓRIA CONSOLIDADA POR CÓDIGO NCM E FUNDAMENTAÇÃO LEGAL"
    ws2["A1"].font = TITLE_FONT
    ws2["A2"] = f"Empresa: {audit_case.company_name} — CNPJ {_format_cnpj(audit_case.cnpj)}"
    ws2["A2"].font = SUBTITLE_FONT

    headers_2 = [
        "NCM",
        "Setor / Enquadramento",
        "Descrição Legal / Amostra",
        "Base Legal",
        "Qtd. Itens",
        "Receita Auditada (R$)",
        "PIS Recuperável (R$)",
        "COFINS Recuperável (R$)",
        "ICMS-ST Recuperável (R$)",
        "Total Crédito (R$)",
    ]
    for col_idx, text in enumerate(headers_2, start=1):
        cell = ws2.cell(row=4, column=col_idx, value=text)
        cell.fill = SUBHEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws2.row_dimensions[4].height = 28

    rates = calculate_anexo1_effective_rates(audit_case.rbt12_cents)
    ncm_groups: dict[str, dict[str, object]] = {}
    for item in items:
        if not (item.is_monofasico_eligible or item.is_icms_st_eligible):
            continue
        key = item.ncm
        grp = ncm_groups.get(key)
        if grp is None:
            classified = classify_ncm(key)
            grp = {
                "ncm": format_ncm(key),
                "sector": item.sector,
                "desc": classified.description if classified.is_monofasico else item.product_description,
                "legal": item.legal_basis,
                "count": 0,
                "rev": 0,
                "mono_base": 0,
                "st_base": 0,
            }
            ncm_groups[key] = grp
        grp["count"] = int(grp["count"]) + 1
        grp["rev"] = int(grp["rev"]) + item.net_revenue_cents
        if item.is_monofasico_eligible:
            grp["mono_base"] = int(grp["mono_base"]) + item.net_revenue_cents
        if item.is_icms_st_eligible:
            grp["st_base"] = int(grp["st_base"]) + item.net_revenue_cents

    computed_ncms: list[dict[str, object]] = []
    with localcontext() as ctx:
        ctx.prec = 28
        for grp in ncm_groups.values():
            mono_base = int(grp["mono_base"])
            st_base = int(grp["st_base"])
            pis_c = _round_cents(Decimal(mono_base) * rates.tau_pis)
            cofins_c = _round_cents(Decimal(mono_base) * rates.tau_cofins)
            icms_c = _round_cents(Decimal(st_base) * rates.tau_icms)
            total_c = pis_c + cofins_c + icms_c
            if total_c <= 0:
                continue
            computed_ncms.append(
                {
                    "ncm": grp["ncm"],
                    "sector": grp["sector"],
                    "desc": grp["desc"],
                    "legal": grp["legal"],
                    "count": grp["count"],
                    "rev": grp["rev"],
                    "pis": pis_c,
                    "cofins": cofins_c,
                    "icms": icms_c,
                    "total": total_c,
                }
            )

    sorted_ncms = sorted(computed_ncms, key=lambda g: (-int(g["total"]), str(g["ncm"])))
    for row_idx, grp in enumerate(sorted_ncms, start=5):
        vals = [
            grp["ncm"],
            grp["sector"],
            grp["desc"],
            grp["legal"],
            grp["count"],
            _cents_to_decimal(int(grp["rev"])),
            _cents_to_decimal(int(grp["pis"])),
            _cents_to_decimal(int(grp["cofins"])),
            _cents_to_decimal(int(grp["icms"])),
            _cents_to_decimal(int(grp["total"])),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws2.cell(row=row_idx, column=col_idx, value=val)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
            if col_idx in (6, 7, 8, 9, 10):
                cell.number_format = BRL_FORMAT

    ws2.freeze_panes = "A5"
    _auto_fit_columns(ws2, min_width=14, max_width=46)

    # =========================================================================
    # ABA 3: Auditoria_Chave_a_Chave
    # =========================================================================
    ws3 = wb.create_sheet(title="Auditoria_Chave_a_Chave")
    ws3["A1"] = "RASTREABILIDADE FORENSE — AUDITORIA ITEM A ITEM POR CHAVE DE ACESSO SEFAZ"
    ws3["A1"].font = TITLE_FONT
    ws3["A2"] = f"Total de itens comerciais auditados: {len(items)}"
    ws3["A2"].font = SUBTITLE_FONT

    headers_3 = [
        "Chave de Acesso (44 dígitos)",
        "Nº Nota",
        "Data Emissão",
        "Competência",
        "Item",
        "Descrição Produto",
        "NCM",
        "CFOP",
        "CSOSN/CST",
        "Balde PGDAS-D",
        "Valor Líquido (R$)",
        "Crédito Apurado Estimado (R$)",
    ]
    for col_idx, text in enumerate(headers_3, start=1):
        cell = ws3.cell(row=4, column=col_idx, value=text)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws3.row_dimensions[4].height = 28

    for row_idx, item in enumerate(items, start=5):
        tax_code = item.csosn or item.cst_icms or "-"
        vals = [
            item.access_key,
            item.invoice_number,
            item.issue_date,
            _format_competency_br(item.competency),
            item.item_number,
            item.product_description,
            format_ncm(item.ncm),
            item.cfop,
            tax_code,
            item.pgdas_bucket,
            _cents_to_decimal(item.net_revenue_cents),
            _cents_to_decimal(item.estimated_total_credit_cents),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws3.cell(row=row_idx, column=col_idx, value=val)
            cell.font = DATA_FONT
            cell.border = THIN_BORDER
            if col_idx in (11, 12):
                cell.number_format = BRL_FORMAT

    ws3.freeze_panes = "A5"
    _auto_fit_columns(ws3, min_width=12, max_width=48)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
