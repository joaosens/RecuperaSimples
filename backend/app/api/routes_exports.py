"""Rotas protegidas para download do dossiê XLSX PGDAS-D e Parecer Técnico White-Label PDF."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlmodel import Session, select

from app.auth import get_optional_auth_tenant
from app.db import get_session
from app.models.entities import AccountingTenant, AuditCase, AuditedSaleItem, CompetencySummary
from app.modules.dossier_exporter.pdf_opinion import generate_technical_opinion_pdf
from app.modules.dossier_exporter.xlsx_pgdas import generate_pgdas_xlsx
from app.services_audit import compute_ncm_findings_for_case, is_audit_paid

router = APIRouter(tags=["exports"])


def _get_paid_audit_or_402(
    session: Session,
    public_token: str,
    auth_tenant: Optional[AccountingTenant],
) -> tuple[AuditCase, Optional[AccountingTenant]]:
    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Auditoria não encontrada.",
        )
    if (
        auth_tenant is not None
        and audit_case.tenant_id is not None
        and audit_case.tenant_id != auth_tenant.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: esta auditoria pertence a outro escritório contábil.",
        )
    tenant = (
        session.get(AccountingTenant, audit_case.tenant_id)
        if audit_case.tenant_id is not None
        else None
    )
    if not is_audit_paid(audit_case, tenant):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                "Dossiê bloqueado. Conclua o pagamento Pix para liberar o download da "
                "planilha PGDAS-D (.XLSX) e do Parecer Técnico White-Label (.PDF)."
            ),
        )
    return audit_case, tenant


@router.get("/api/public/audits/{public_token}/export-xlsx")
def export_pgdas_xlsx(
    public_token: str,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> Response:
    """Download official PGDAS-D XLSX workbook (requires PAID status, otherwise HTTP 402)."""
    audit_case, tenant = _get_paid_audit_or_402(session, public_token, auth_tenant)
    competencies = list(
        session.exec(
            select(CompetencySummary)
            .where(CompetencySummary.audit_case_id == audit_case.id)
            .order_by(CompetencySummary.competency)
        ).all()
    )
    items = list(
        session.exec(
            select(AuditedSaleItem)
            .where(AuditedSaleItem.audit_case_id == audit_case.id)
            .order_by(
                AuditedSaleItem.competency,
                AuditedSaleItem.invoice_number,
                AuditedSaleItem.item_number,
            )
        ).all()
    )

    firm_name = audit_case.white_label_firm_name or (tenant.firm_name if tenant else None)
    firm_cnpj = audit_case.white_label_firm_cnpj or (tenant.firm_cnpj if tenant else None)

    xlsx_bytes = generate_pgdas_xlsx(
        audit_case=audit_case,
        competencies=competencies,
        items=items,
        accounting_firm_name=firm_name,
        accounting_firm_cnpj=firm_cnpj,
    )
    filename = f"PGDAS_Retificacao_{audit_case.cnpj}_{audit_case.public_token}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/api/public/audits/{public_token}/export-pdf")
def export_technical_opinion_pdf(
    public_token: str,
    firm_name: Optional[str] = Query(default=None, max_length=200),
    firm_cnpj: Optional[str] = Query(default=None, max_length=20),
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> Response:
    """Download White-Label executive technical opinion PDF (requires PAID, otherwise HTTP 402)."""
    audit_case, tenant = _get_paid_audit_or_402(session, public_token, auth_tenant)
    competencies = list(
        session.exec(
            select(CompetencySummary)
            .where(CompetencySummary.audit_case_id == audit_case.id)
            .order_by(CompetencySummary.competency)
        ).all()
    )
    items = list(
        session.exec(
            select(AuditedSaleItem).where(AuditedSaleItem.audit_case_id == audit_case.id)
        ).all()
    )
    findings = compute_ncm_findings_for_case(audit_case=audit_case, items=items)

    resolved_firm_name = (
        (firm_name or "").strip()
        or audit_case.white_label_firm_name
        or (tenant.firm_name if tenant else None)
    )
    resolved_firm_cnpj = (
        (firm_cnpj or "").strip()
        or audit_case.white_label_firm_cnpj
        or (tenant.firm_cnpj if tenant else None)
    )

    pdf_bytes = generate_technical_opinion_pdf(
        audit_case=audit_case,
        competencies=competencies,
        findings=findings,
        accounting_firm_name=resolved_firm_name,
        accounting_firm_cnpj=resolved_firm_cnpj,
    )
    filename = f"Parecer_Tecnico_{audit_case.cnpj}_{audit_case.public_token}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
