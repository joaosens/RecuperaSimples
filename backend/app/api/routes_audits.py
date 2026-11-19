"""Rotas FastAPI para ingestão de lotes ZIP/XML, carteira de auditorias e Paywall server-side."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlmodel import Session, select

from app.auth import get_optional_auth_tenant, get_optional_tenant
from app.config import get_settings
from app.db import get_session
from app.models.entities import AccountingTenant, AuditCase
from app.modules.xml_batch_ingestor.nfe_nfce_parser import XmlSecurityError
from app.modules.xml_batch_ingestor.zip_guard import ZipSecurityError, extract_xml_files_from_zip
from app.schemas.api import (
    AuditListItem,
    AuditListResponse,
    AuditPortfolioKPIs,
    CreateAuditUploadResponse,
    PublicAuditResponse,
    RunSampleRequest,
    UnlockAuditRequest,
    UnlockAuditResponse,
)
from app.seed import SAMPLE_BATCHES_DIR, SAMPLE_CATALOG, ensure_sample_batches_exist, run_seed
from app.services_audit import (
    build_public_audit_response,
    extract_uploaded_xml_entries,
    ingest_and_persist_audit,
    is_audit_paid,
)

router = APIRouter(tags=["audits"])
UPLOAD_READ_CHUNK_BYTES = 65_536


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(UPLOAD_READ_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Arquivo '{upload.filename}' excede o limite máximo permitido.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("/api/demo/seed")
def trigger_demo_seed(session: Session = Depends(get_session)) -> dict[str, int | str]:
    """Ensure sample ZIP fixtures, NCM catalog, and demo tenant + audits are populated."""
    summary = run_seed(session, force_demo_audits=True)
    return {"status": "seeded", **summary}


@router.post(
    "/api/audits/upload",
    response_model=CreateAuditUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_audit_batch(
    files: list[UploadFile] = File(...),
    company_name: str = Form(...),
    cnpj: str = Form(...),
    rbt12_cents: int = Form(...),
    already_segregated_pis_cofins: bool = Form(False),
    already_segregated_icms_st: bool = Form(False),
    tenant: AccountingTenant = Depends(get_optional_tenant),
    session: Session = Depends(get_session),
) -> CreateAuditUploadResponse:
    """Ingest .zip or multiple .xml files, run deterministic audit, and return public_token."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Envie ao menos um arquivo .zip ou .xml.",
        )

    settings = get_settings()
    max_total_bytes = settings.MAX_ZIP_UNCOMPRESSED_MB * 1024 * 1024
    if len(files) > settings.MAX_ZIP_FILES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Quantidade de arquivos excede o limite de {settings.MAX_ZIP_FILES}.",
        )

    payloads: list[tuple[str, bytes]] = []
    total_upload_bytes = 0
    for f in files:
        name = f.filename or "upload.xml"
        lower = name.lower()
        if not (lower.endswith(".zip") or lower.endswith(".xml")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Formato não suportado para '{name}'. Envie arquivos .zip ou .xml.",
            )
        content = await _read_upload_bounded(f, max_total_bytes - total_upload_bytes)
        total_upload_bytes += len(content)
        payloads.append((name, content))

    try:
        xml_entries = extract_uploaded_xml_entries(payloads)
        audit_case = ingest_and_persist_audit(
            session=session,
            company_name=company_name,
            cnpj=cnpj,
            rbt12_cents=rbt12_cents,
            already_segregated_pis_cofins=already_segregated_pis_cofins,
            already_segregated_icms_st=already_segregated_icms_st,
            xml_entries=xml_entries,
            source_label="upload",
            is_unlocked=False,
            tenant_id=tenant.id,
            white_label_firm_name=tenant.firm_name,
            white_label_firm_cnpj=tenant.firm_cnpj,
        )
    except (ZipSecurityError, XmlSecurityError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return CreateAuditUploadResponse(
        public_token=audit_case.public_token,
        company_name=audit_case.company_name,
        total_recoverable_cents=audit_case.total_recoverable_cents,
        invoices_processed=audit_case.invoices_processed,
        cancelled_ignored_count=audit_case.cancelled_ignored_count,
        is_unlocked=is_audit_paid(audit_case, tenant),
    )


@router.post(
    "/api/audits/run-sample/{sample_slug}",
    response_model=CreateAuditUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def run_sample_audit(
    sample_slug: str,
    payload: Optional[RunSampleRequest] = None,
    tenant: AccountingTenant = Depends(get_optional_tenant),
    session: Session = Depends(get_session),
) -> CreateAuditUploadResponse:
    """Run one of the 3 bundled SEFAZ sample batches in 1 click under active tenant."""
    slug = sample_slug.strip().lower()
    if slug not in SAMPLE_CATALOG:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lote de demonstração '{sample_slug}' não encontrado. Opções: drogaria, autopecas, bebidas.",
        )

    ensure_sample_batches_exist()
    cfg = SAMPLE_CATALOG[slug]
    zip_path = SAMPLE_BATCHES_DIR / str(cfg["zip_name"])
    xml_entries = extract_xml_files_from_zip(zip_path.read_bytes())

    req = payload or RunSampleRequest()
    rbt12 = req.rbt12_cents or int(cfg["default_rbt12_cents"])

    try:
        audit_case = ingest_and_persist_audit(
            session=session,
            company_name=str(cfg["company_name"]),
            cnpj=str(cfg["cnpj"]),
            rbt12_cents=rbt12,
            already_segregated_pis_cofins=req.already_segregated_pis_cofins,
            already_segregated_icms_st=req.already_segregated_icms_st,
            xml_entries=xml_entries,
            source_label=f"sample:{slug}",
            is_unlocked=False,
            tenant_id=tenant.id,
            white_label_firm_name=tenant.firm_name,
            white_label_firm_cnpj=tenant.firm_cnpj,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return CreateAuditUploadResponse(
        public_token=audit_case.public_token,
        company_name=audit_case.company_name,
        total_recoverable_cents=audit_case.total_recoverable_cents,
        invoices_processed=audit_case.invoices_processed,
        cancelled_ignored_count=audit_case.cancelled_ignored_count,
        is_unlocked=is_audit_paid(audit_case, tenant),
    )


@router.get("/api/audits", response_model=AuditListResponse)
def list_audits(
    tenant: AccountingTenant = Depends(get_optional_tenant),
    session: Session = Depends(get_session),
) -> AuditListResponse:
    """List accounting firm audit portfolio scoped strictly to active tenant."""
    cases = list(
        session.exec(
            select(AuditCase)
            .where(AuditCase.tenant_id == tenant.id)
            .order_by(AuditCase.created_at.desc(), AuditCase.id.desc())
        ).all()
    )
    items = [
        AuditListItem(
            public_token=c.public_token,
            company_name=c.company_name,
            cnpj=c.cnpj,
            rbt12_cents=c.rbt12_cents,
            anexo_bracket=c.anexo_bracket,
            effective_rate_str=c.effective_rate_str,
            total_commercial_revenue_cents=c.total_commercial_revenue_cents,
            total_recoverable_cents=c.total_recoverable_cents,
            invoices_processed=c.invoices_processed,
            cancelled_ignored_count=c.cancelled_ignored_count,
            is_unlocked=is_audit_paid(c, tenant),
            payment_status="PAID" if is_audit_paid(c, tenant) else c.payment_status,
            source_label=c.source_label,
            created_at=c.created_at,
        )
        for c in cases
    ]
    kpis = AuditPortfolioKPIs(
        total_audits=len(cases),
        unlocked_audits=sum(1 for c in cases if is_audit_paid(c, tenant)),
        total_audited_revenue_cents=sum(c.total_commercial_revenue_cents for c in cases),
        total_credits_identified_cents=sum(c.total_recoverable_cents for c in cases),
    )
    return AuditListResponse(kpis=kpis, audits=items)


@router.get("/api/public/audits/{public_token}", response_model=PublicAuditResponse)
def get_public_audit(
    public_token: str,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> PublicAuditResponse:
    """Return server-side paywall-enforced diagnostic report with cross-tenant isolation."""
    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada.")
    if (
        auth_tenant is not None
        and audit_case.tenant_id is not None
        and audit_case.tenant_id != auth_tenant.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: esta auditoria pertence a outro escritório contábil.",
        )

    return build_public_audit_response(session, audit_case)


@router.post("/api/public/audits/{public_token}/unlock", response_model=UnlockAuditResponse)
def unlock_public_audit(
    public_token: str,
    payload: Optional[UnlockAuditRequest] = None,
    auth_tenant: Optional[AccountingTenant] = Depends(get_optional_auth_tenant),
    session: Session = Depends(get_session),
) -> UnlockAuditResponse:
    """Confirm Pix / partner checkout and mark audit PAID."""
    settings = get_settings()
    if settings.ENV.strip().lower() in {"production", "prod"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Desbloqueio direto desabilitado em produção. A liberação exige confirmação via gateway/webhook Pix.",
        )

    audit_case = session.exec(
        select(AuditCase).where(AuditCase.public_token == public_token)
    ).first()
    if audit_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada.")
    if (
        auth_tenant is not None
        and audit_case.tenant_id is not None
        and audit_case.tenant_id != auth_tenant.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: esta auditoria pertence a outro escritório contábil.",
        )

    req = payload or UnlockAuditRequest()
    channel = (
        f"CUPOM:{req.promo_code.strip().upper()}"
        if req.promo_code and req.promo_code.strip()
        else req.payment_method
    )

    if not audit_case.is_unlocked or audit_case.payment_status != "PAID":
        audit_case.is_unlocked = True
        audit_case.payment_status = "PAID"
        audit_case.payment_provider = req.payment_method
        audit_case.unlock_channel = channel
        audit_case.unlocked_at = audit_case.unlocked_at or datetime.now(timezone.utc)
        session.add(audit_case)
        session.commit()
        session.refresh(audit_case)

    return UnlockAuditResponse(
        public_token=audit_case.public_token,
        is_unlocked=audit_case.is_unlocked,
        payment_status=audit_case.payment_status,
        unlock_channel=audit_case.unlock_channel or channel,
        unlocked_at=audit_case.unlocked_at or datetime.now(timezone.utc),
    )
