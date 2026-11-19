"""Rotas públicas de consulta NCM Monofásico (SEO orgânico) e simulador Anexo I."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status

from app.modules.tax_knowledge_base.anexo1_tables import calculate_anexo1_effective_rates
from app.modules.tax_knowledge_base.monofasico_catalog import search_ncm_catalog
from app.schemas.api import (
    Anexo1PreviewResponse,
    NcmSearchResponse,
    NcmSearchResultItem,
)

router = APIRouter(tags=["tools"])


@router.get("/api/tools/ncm-search", response_model=NcmSearchResponse)
def ncm_search(
    q: str = Query(default="", description="Código NCM ou nome do produto"),
    limit: int = Query(default=25, ge=1, le=100),
) -> NcmSearchResponse:
    """Search deterministic federal NCM monophasic catalog by code or product name."""
    items = search_ncm_catalog(q, limit=limit)
    results = [
        NcmSearchResultItem(
            ncm_code=item.ncm_code,
            formatted_ncm=item.formatted_ncm,
            is_monofasico=item.is_monofasico,
            status_label=item.status_label,
            sector=item.sector,
            sector_label=item.sector_label,
            description=item.description,
            legal_basis=item.legal_basis,
            notes=item.notes,
        )
        for item in items
    ]
    return NcmSearchResponse(query=q, total_results=len(results), results=results)


@router.get("/api/tools/anexo1-preview", response_model=Anexo1PreviewResponse)
def anexo1_preview(
    rbt12_cents: int = Query(..., gt=0, le=480_000_000),
) -> Anexo1PreviewResponse:
    """Calculate Anexo I bracket, effective rate, and tax shares for a given RBT12."""
    try:
        res = calculate_anexo1_effective_rates(rbt12_cents)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return Anexo1PreviewResponse(
        rbt12_cents=res.rbt12_cents,
        bracket=res.bracket,
        nominal_rate_bps=res.nominal_rate_bps,
        deduction_cents=res.deduction_cents,
        effective_rate_bps=res.effective_rate_bps,
        effective_rate_str=res.effective_rate_percent_str,
        pis_share_bps=res.pis_share_bps,
        cofins_share_bps=res.cofins_share_bps,
        icms_share_bps=res.icms_share_bps,
        sublimite_icms_outside_das=res.sublimite_icms_outside_das,
    )
