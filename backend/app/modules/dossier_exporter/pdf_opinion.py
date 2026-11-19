"""Gerador do Parecer Técnico Executivo e Memória de Restituição em PDF (pure-Python via fpdf2)."""

from __future__ import annotations

import re
from typing import Sequence

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.models.entities import AuditCase, CompetencySummary
from app.schemas.api import UnlockedNcmFinding

_C1_RE = re.compile(r"[\u0080-\u009f\u200b\ufeff]")


def _pdf_safe(text: str) -> str:
    """Normalize typography so standard Helvetica Latin-1 PDF fonts render cleanly without exceptions."""
    replacements = {
        "—": "-",
        "–": "-",
        "\u2212": "-",
        "\u2011": "-",
        "•": "*",
        "→": "->",
        "“": '"',
        "”": '"',
        "’": "'",
        "‘": "'",
        "…": "...",
        "€": "EUR",
        "™": "(TM)",
        "®": "(R)",
        "≥": ">=",
        "≤": "<=",
        "≠": "!=",
        "\u00a0": " ",
    }
    out = _C1_RE.sub("", text or "")
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", errors="replace").decode("latin-1")


def _fmt_brl(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    abs_cents = abs(cents)
    reais = abs_cents // 100
    centavos = abs_cents % 100
    reais_str = f"{reais:,}".replace(",", ".")
    return f"{sign}R$ {reais_str},{centavos:02d}"


def _fmt_cnpj(cnpj: str) -> str:
    d = "".join(ch for ch in cnpj if ch.isdigit()).zfill(14)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:14]}"


def _fmt_bps(bps: int) -> str:
    return f"{bps // 100},{bps % 100:02d}%"


def _fmt_comp(comp: str) -> str:
    if len(comp) == 7 and "-" in comp:
        y, m = comp.split("-", 1)
        return f"{m}/{y}"
    return comp


class _OpinionPDF(FPDF):
    def __init__(
        self,
        *,
        accounting_firm_name: str | None = None,
        accounting_firm_cnpj: str | None = None,
    ) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.accounting_firm_name = (accounting_firm_name or "").strip() or None
        clean_cnpj = "".join(ch for ch in (accounting_firm_cnpj or "") if ch.isdigit())
        self.accounting_firm_cnpj = _fmt_cnpj(clean_cnpj) if len(clean_cnpj) == 14 else None

    def header(self) -> None:
        self.set_fill_color(15, 23, 42)
        self.rect(0, 0, 210, 18, "F")
        self.set_xy(12, 5)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(255, 255, 255)
        left_title = (
            f"{self.accounting_firm_name.upper()} | PARECER TÉCNICO"
            if self.accounting_firm_name
            else "RECUPERASIMPLES XML | PARECER TÉCNICO TRIBUTÁRIO"
        )
        self.cell(
            124,
            8,
            _pdf_safe(left_title[:58]),
            border=0,
            new_x=XPos.RIGHT,
            new_y=YPos.TOP,
            align="L",
        )
        self.set_font("Helvetica", "", 8)
        self.set_text_color(167, 243, 208)
        right_subtitle = (
            f"CNPJ: {self.accounting_firm_cnpj}"
            if self.accounting_firm_cnpj
            else "Auditoria Determinística LC 123/2006"
        )
        self.cell(
            62,
            8,
            _pdf_safe(right_subtitle),
            border=0,
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
            align="R",
        )
        self.ln(6)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        if self.accounting_firm_name:
            cnpj_part = f" (CNPJ {self.accounting_firm_cnpj})" if self.accounting_firm_cnpj else ""
            footer_label = (
                f"{self.accounting_firm_name}{cnpj_part} | Dossiê PGDAS-D (RecuperaSimples XML) | Página {self.page_no()}"
            )
        else:
            footer_label = (
                f"RecuperaSimples XML - Dossiê Oficial de Retificação PGDAS-D | Página {self.page_no()}"
            )
        self.cell(
            0,
            8,
            _pdf_safe(footer_label),
            border=0,
            new_x=XPos.RIGHT,
            new_y=YPos.TOP,
            align="C",
        )


def generate_technical_opinion_pdf(
    *,
    audit_case: AuditCase,
    competencies: Sequence[CompetencySummary],
    findings: Sequence[UnlockedNcmFinding],
    accounting_firm_name: str | None = None,
    accounting_firm_cnpj: str | None = None,
) -> bytes:
    """Generate executive legal-technical recovery opinion PDF via fpdf2 with White-Label header."""
    pdf = _OpinionPDF(
        accounting_firm_name=accounting_firm_name,
        accounting_firm_cnpj=accounting_firm_cnpj,
    )
    author_label = (
        f"{pdf.accounting_firm_name} ({pdf.accounting_firm_cnpj})"
        if pdf.accounting_firm_name and pdf.accounting_firm_cnpj
        else (pdf.accounting_firm_name or "RecuperaSimples XML")
    )
    pdf.set_title(_pdf_safe(f"Parecer Técnico PGDAS-D - {audit_case.company_name}"))
    pdf.set_author(_pdf_safe(author_label))
    pdf.set_creator(_pdf_safe(f"RecuperaSimples XML White-Label ({author_label})"))
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # =========================================================================
    # CAPA / IDENTIFICAÇÃO EXECUTIVA
    # =========================================================================
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        9,
        _pdf_safe("PARECER TÉCNICO E MEMÓRIA DE RESTITUIÇÃO PGDAS-D"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
        align="L",
    )
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            "Apuração determinística de créditos de PIS/COFINS Monofásico e ICMS-ST recolhidos a maior "
            "no Simples Nacional (Anexo I - Comércio), fundamentada nos documentos fiscais eletrônicos "
            "(NF-e Modelo 55 e NFC-e Modelo 65) auditados item a item."
        ),
    )
    pdf.ln(4)

    # Box Empresa (+ Escritório Contábil White-Label)
    has_firm = bool(pdf.accounting_firm_name)
    box_height = 34 if has_firm else 28
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(10, pdf.get_y(), 190, box_height, "DF")
    y_box = pdf.get_y() + 3
    pdf.set_xy(14, y_box)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        180,
        6,
        _pdf_safe(f"Contribuinte: {audit_case.company_name}"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        90,
        5,
        _pdf_safe(f"CNPJ: {_fmt_cnpj(audit_case.cnpj)}"),
        border=0,
        new_x=XPos.RIGHT,
        new_y=YPos.TOP,
    )
    pdf.cell(
        90,
        5,
        _pdf_safe(f"RBT12 Informada: {_fmt_brl(audit_case.rbt12_cents)}"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_x(14)
    pdf.cell(
        90,
        5,
        _pdf_safe(
            f"Enquadramento Anexo I: {audit_case.anexo_bracket}ª Faixa (Alíquota Efetiva {audit_case.effective_rate_str})"
        ),
        border=0,
        new_x=XPos.RIGHT,
        new_y=YPos.TOP,
    )
    pdf.cell(
        90,
        5,
        _pdf_safe(
            f"Notas Válidas: {audit_case.invoices_processed} | Canceladas Expurgadas: {audit_case.cancelled_ignored_count}"
        ),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_x(14)
    pdf.cell(
        180,
        5,
        _pdf_safe(f"Protocolo da Auditoria: {audit_case.public_token}"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    if has_firm:
        pdf.set_x(14)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(30, 41, 59)
        cnpj_txt = f" | CNPJ: {pdf.accounting_firm_cnpj}" if pdf.accounting_firm_cnpj else ""
        pdf.cell(
            180,
            5,
            _pdf_safe(f"Escritório Contábil Responsável: {pdf.accounting_firm_name}{cnpj_txt}"),
            border=0,
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
    pdf.ln(6)

    # Box Valor Total Recuperável
    pdf.set_fill_color(236, 253, 245)
    pdf.set_draw_color(16, 185, 129)
    y_kpi = pdf.get_y()
    pdf.rect(10, y_kpi, 190, 26, "DF")
    pdf.set_xy(14, y_kpi + 3)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(6, 95, 70)
    pdf.cell(
        0,
        5,
        _pdf_safe("CREDITO TOTAL ATUALIZADO PASSIVEL DE RESTITUICAO EM CONTA CORRENTE:"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_x(14)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        95,
        9,
        _pdf_safe(_fmt_brl(audit_case.total_recoverable_cents)),
        border=0,
        new_x=XPos.RIGHT,
        new_y=YPos.TOP,
    )
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        90,
        9,
        _pdf_safe(
            f"Principal: {_fmt_brl(audit_case.total_principal_cents)}  |  SELIC Est.: {_fmt_brl(audit_case.total_selic_cents)}"
        ),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
        align="R",
    )
    pdf.set_x(14)
    pdf.cell(
        0,
        5,
        _pdf_safe(
            f"PIS Monofasico: {_fmt_brl(audit_case.pis_recoverable_cents)}  |  "
            f"COFINS Monofasica: {_fmt_brl(audit_case.cofins_recoverable_cents)}  |  "
            f"ICMS-ST: {_fmt_brl(audit_case.icms_st_recoverable_cents)}"
        ),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(7)

    # =========================================================================
    # MEMÓRIA MATEMÁTICA DO ANEXO I
    # =========================================================================
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        7,
        _pdf_safe("1. Memoria Matematica da Aliquota Efetiva (LC 123/2006 - Anexo I)"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            f"Com base na Receita Bruta Acumulada em 12 meses (RBT12) de {_fmt_brl(audit_case.rbt12_cents)}, "
            f"a empresa enquadra-se na {audit_case.anexo_bracket}a Faixa do Anexo I (Comercio), com aliquota nominal de "
            f"{_fmt_bps(audit_case.nominal_rate_bps)} e aliquota efetiva apurada de {audit_case.effective_rate_str}. "
            f"A reparticao oficial dentro do DAS corresponde a {_fmt_bps(audit_case.pis_share_bps)} para PIS/Pasep, "
            f"{_fmt_bps(audit_case.cofins_share_bps)} para COFINS e {_fmt_bps(audit_case.icms_share_bps)} para ICMS."
        ),
    )
    pdf.ln(4)

    # =========================================================================
    # TABELA POR COMPETÊNCIA
    # =========================================================================
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        7,
        _pdf_safe("2. Demonstrativo Mensal por Competencia (PGDAS-D)"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    cols = [22, 34, 34, 34, 33, 33]
    headers = ["Comp.", "Receita Auditada", "DAS Original", "DAS Retificado", "Principal", "Total c/ SELIC"]
    for idx, (w, h) in enumerate(zip(cols, headers)):
        is_last = idx == len(cols) - 1
        pdf.cell(
            w,
            7,
            _pdf_safe(h),
            border=1,
            new_x=XPos.LMARGIN if is_last else XPos.RIGHT,
            new_y=YPos.NEXT if is_last else YPos.TOP,
            align="C",
            fill=True,
        )

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(15, 23, 42)
    for comp in sorted(competencies, key=lambda c: c.competency):
        pdf.cell(cols[0], 6, _pdf_safe(_fmt_comp(comp.competency)), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="C")
        pdf.cell(cols[1], 6, _pdf_safe(_fmt_brl(comp.total_commercial_revenue_cents)), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="R")
        pdf.cell(cols[2], 6, _pdf_safe(_fmt_brl(comp.das_original_cents)), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="R")
        pdf.cell(cols[3], 6, _pdf_safe(_fmt_brl(comp.das_rectified_cents)), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="R")
        pdf.cell(cols[4], 6, _pdf_safe(_fmt_brl(comp.principal_recoverable_cents)), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="R")
        pdf.cell(cols[5], 6, _pdf_safe(_fmt_brl(comp.total_updated_cents)), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")

    pdf.ln(5)

    # =========================================================================
    # FUNDAMENTAÇÃO LEGAL E PRINCIPAIS NCMs
    # =========================================================================
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        7,
        _pdf_safe("3. Fundamentacao Legal Expressa e Principais NCMs Auditados"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            "Nos termos do art. 18, par. 4o-A, inciso I da Lei Complementar no 123/2006, os contribuintes optantes pelo "
            "Simples Nacional devem segregar as receitas sujeitas a tributacao concentrada (monofasica) de PIS/COFINS "
            "e substituicao tributaria de ICMS-ST, sob pena de bitributacao indevida. Aplicam-se ao presente levantamento:\n"
            "* Lei no 10.147/2000 (art. 1o, I, 'a' e 'b'): Medicamentos, perfumaria, cosmeticos e higiene pessoal.\n"
            "* Lei no 10.485/2002 (arts. 3o e 5o, Anexos I e II): Autopecas, pneus, camaras de ar e baterias.\n"
            "* Lei no 13.097/2015 (arts. 14 a 36): Bebidas frias (aguas, refrigerantes, cervejas e energeticos).\n"
            "* Lei no 9.718/1998 e Lei no 11.116/2005: Combustiveis derivados de petroleo, etanol e GLP."
        ),
    )
    pdf.ln(3)

    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    ncm_cols = [24, 70, 56, 40]
    ncm_headers = ["NCM", "Base Legal", "Receita Auditada", "Credito Total"]
    for idx, (w, h) in enumerate(zip(ncm_cols, ncm_headers)):
        is_last = idx == len(ncm_cols) - 1
        pdf.cell(
            w,
            7,
            _pdf_safe(h),
            border=1,
            new_x=XPos.LMARGIN if is_last else XPos.RIGHT,
            new_y=YPos.NEXT if is_last else YPos.TOP,
            align="C",
            fill=True,
        )

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(15, 23, 42)
    for finding in findings[:15]:
        pdf.cell(ncm_cols[0], 6, _pdf_safe(finding.formatted_ncm), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="C")
        pdf.cell(ncm_cols[1], 6, _pdf_safe(finding.legal_basis[:38]), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="L")
        pdf.cell(ncm_cols[2], 6, _pdf_safe(_fmt_brl(finding.audited_revenue_cents)), border=1, new_x=XPos.RIGHT, new_y=YPos.TOP, align="R")
        pdf.cell(ncm_cols[3], 6, _pdf_safe(_fmt_brl(finding.total_credit_cents)), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")

    pdf.ln(5)

    # =========================================================================
    # ROTEIRO OPERACIONAL DE RESTITUIÇÃO
    # =========================================================================
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0,
        7,
        _pdf_safe("4. Roteiro Operacional de Retificacao PGDAS-D e Pedido de Restituicao"),
        border=0,
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            "1. Acesse o Portal do Simples Nacional > PGDAS-D > Retificacao da Declaracao para cada competencia.\n"
            "2. Informe os 4 valores exatos constantes da Aba 'Quadro_Retificacao_PGDAS' da planilha XLSX anexa "
            "(separando receitas Com/Sem ST e Com/Sem Tributacao Monofasica de PIS/COFINS).\n"
            "3. Transmita a declaracao retificadora. O saldo pago a maior de PIS/COFINS sera disponibilizado no "
            "Pedido Eletronico de Restituicao do Simples Nacional (Portal e-CAC) para deposito em conta corrente "
            "da pessoa juridica em ate 60 dias, atualizado pela taxa SELIC acumulada.\n"
            "4. Para a parcela de ICMS-ST, protocolar pedido de restituicao/compensacao perante a SEFAZ estadual "
            "ou compensar com debitos proprios conforme regulamento estadual."
        ),
    )

    output = pdf.output()
    if isinstance(output, (bytes, bytearray)):
        return bytes(output)
    return str(output).encode("latin-1")
