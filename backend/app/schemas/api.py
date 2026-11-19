"""Contratos Pydantic v2 da API REST, incluindo separação estrita do Paywall server-side."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class UnlockedNcmFinding(BaseModel):
    """Achado NCM aberto (amostra de 2 itens quando bloqueado ou lista completa quando liberado)."""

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


class LockedNcmFindingPreview(BaseModel):
    """Representação mascarada pelo servidor quando is_unlocked == False."""

    ncm_code: str = "****.**.**"
    formatted_ncm: str = "****.**.**"
    sector_hint: str
    product_sample: str = "[DESBLOQUEIE O DOSSIÊ PARA VER ESTE ITEM]"
    items_count: int
    is_locked: bool = True


class CompetencySummaryResponse(BaseModel):
    """Totais mensais PGDAS-D expostos apenas após o desbloqueio."""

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


class PublicAuditResponse(BaseModel):
    """Resposta do diagnóstico público blindado pelo Paywall Cavalo de Troia."""

    public_token: str
    company_name: str
    cnpj: str
    rbt12_cents: int
    anexo_bracket: int
    nominal_rate_bps: int
    effective_rate_bps: int
    effective_rate_str: str
    pis_share_bps: int
    cofins_share_bps: int
    icms_share_bps: int
    already_segregated_pis_cofins: bool
    already_segregated_icms_st: bool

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

    is_unlocked: bool
    payment_status: str = "LOCKED"
    payment_provider: Optional[str] = None
    external_charge_id: Optional[str] = None
    pix_copy_paste: Optional[str] = None
    pix_qr_base64: Optional[str] = None
    white_label_firm_name: Optional[str] = None
    white_label_firm_cnpj: Optional[str] = None
    unlock_price_cents: int
    unlocked_at: Optional[datetime] = None
    created_at: datetime

    # Paywall Server-Side: no máximo 2 grupos completos quando is_unlocked == False.
    sample_unlocked_findings: list[UnlockedNcmFinding]
    locked_findings_preview: list[LockedNcmFindingPreview]
    total_findings_count: int
    locked_findings_count: int

    # Competências e quadros PGDAS-D ficam vazios até o desbloqueio.
    competencies: list[CompetencySummaryResponse]
    locked_competencies_count: int


class AuditListItem(BaseModel):
    """Item da carteira de auditorias do escritório contábil."""

    public_token: str
    company_name: str
    cnpj: str
    rbt12_cents: int
    anexo_bracket: int
    effective_rate_str: str
    total_commercial_revenue_cents: int
    total_recoverable_cents: int
    invoices_processed: int
    cancelled_ignored_count: int
    is_unlocked: bool
    payment_status: str = "LOCKED"
    source_label: str
    created_at: datetime


class AuditPortfolioKPIs(BaseModel):
    """Indicadores globais da carteira contábil."""

    total_audits: int
    unlocked_audits: int
    total_audited_revenue_cents: int
    total_credits_identified_cents: int


class AuditListResponse(BaseModel):
    """Resposta da listagem de auditorias."""

    kpis: AuditPortfolioKPIs
    audits: list[AuditListItem]


class CreateAuditUploadResponse(BaseModel):
    """Retorno imediato após ingestão de lote .ZIP/.XML."""

    public_token: str
    company_name: str
    total_recoverable_cents: int
    invoices_processed: int
    cancelled_ignored_count: int
    is_unlocked: bool


class RunSampleRequest(BaseModel):
    """Payload opcional para executar lote de demonstração com RBT12 customizável."""

    rbt12_cents: Optional[int] = Field(default=None, gt=0, le=480_000_000)
    already_segregated_pis_cofins: bool = False
    already_segregated_icms_st: bool = False


class UnlockAuditRequest(BaseModel):
    """Payload de confirmação de pagamento Pix / cupom parceiro."""

    payment_method: str = Field(default="PIX_INSTANTANEO", max_length=64)
    promo_code: Optional[str] = Field(default=None, max_length=64)


class UnlockAuditResponse(BaseModel):
    """Confirmação de desbloqueio do dossiê."""

    public_token: str
    is_unlocked: bool
    payment_status: str = "PAID"
    unlock_channel: str
    unlocked_at: datetime


class TenantSummaryOut(BaseModel):
    """Dados do escritório contábil (tenant multi-empresa)."""

    id: int
    slug: str
    firm_name: str
    firm_cnpj: str
    plan_status: str
    created_at: datetime


class TenantUserOut(BaseModel):
    """Dados do usuário autenticado do escritório contábil."""

    id: int
    tenant_id: int
    email: str
    full_name: str
    role: str


class AuthRegisterRequest(BaseModel):
    """Cadastro de novo escritório contábil e usuário administrador."""

    firm_name: str = Field(..., min_length=2, max_length=200)
    cnpj: Optional[str] = Field(default=None, max_length=20)
    firm_cnpj: Optional[str] = Field(default=None, max_length=20)
    full_name: Optional[str] = Field(default=None, max_length=200)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)


class AuthLoginRequest(BaseModel):
    """Login com e-mail e senha."""

    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=1, max_length=128)


class AuthSessionResponse(BaseModel):
    """Resposta de autenticação com JWT Bearer e contexto do tenant."""

    access_token: str
    token_type: str = "bearer"
    user: TenantUserOut
    tenant: TenantSummaryOut


class AuthMeResponse(BaseModel):
    """Perfil autenticado corrente."""

    user: TenantUserOut
    tenant: TenantSummaryOut


class TenantBrandingRequest(BaseModel):
    """Configuração White-Label padrão do escritório para PDFs executivos."""

    firm_name: str = Field(..., min_length=2, max_length=200)
    firm_cnpj: str = Field(..., min_length=14, max_length=20)


class WhiteLabelUpdateRequest(BaseModel):
    """Configuração White-Label específica de uma auditoria."""

    firm_name: str = Field(..., min_length=2, max_length=200)
    firm_cnpj: str = Field(..., min_length=14, max_length=20)


class TenantPortfolioClientRow(BaseModel):
    """Visão consolidada por CNPJ cliente dentro da carteira do escritório."""

    cnpj: str
    company_name: str
    audits_count: int
    latest_public_token: str
    latest_competency: str
    total_commercial_revenue_cents: int
    total_recoverable_cents: int
    monthly_status: str  # PAID | PENDING_PIX | LOCKED
    updated_at: datetime


class TenantPortfolioKpis(BaseModel):
    """KPIs consolidados da carteira contábil isolada por tenant_id."""

    total_cnpjs: int
    total_audits: int
    paid_audits: int
    pending_audits: int
    total_audited_revenue_cents: int
    total_recoverable_cents: int


class TenantPortfolioResponse(BaseModel):
    """Resposta completa da Visão Geral da Carteira Contábil."""

    tenant: TenantSummaryOut
    kpis: TenantPortfolioKpis
    clients: list[TenantPortfolioClientRow]


class CheckoutPixRequest(BaseModel):
    """Solicitação de geração de cobrança Pix (Mercado Pago ou simulador dev)."""

    provider: str = Field(default="MERCADOPAGO", max_length=32)
    payer_email: Optional[str] = Field(default=None, max_length=200)


class CheckoutPixResponse(BaseModel):
    """Payload de cobrança Pix gerada para desbloqueio do dossiê."""

    public_token: str
    payment_status: str
    payment_provider: str
    external_charge_id: str
    amount_cents: int
    pix_copy_paste: str
    pix_qr_base64: Optional[str] = None


class CheckoutCardRequest(BaseModel):
    """Solicitação de preferência de pagamento por Cartão de Crédito (Mercado Pago)."""

    payer_email: Optional[str] = Field(default=None, max_length=200)


class CheckoutCardResponse(BaseModel):
    """Payload de redirecionamento para checkout de Cartão de Crédito (Mercado Pago)."""

    public_token: str
    payment_status: str
    payment_provider: str
    preference_id: str
    amount_cents: int
    checkout_url: str


class WebhookAckResponse(BaseModel):
    """Confirmação de processamento do webhook de pagamento."""

    received: bool
    payment_status: str
    public_token: Optional[str] = None
    tenant_id: Optional[int] = None


class NcmSearchResultItem(BaseModel):
    """Resultado de consulta na micro-ferramenta SEO de NCM."""

    ncm_code: str
    formatted_ncm: str
    is_monofasico: bool
    status_label: str
    sector: str
    sector_label: str
    description: str
    legal_basis: str
    notes: str


class NcmSearchResponse(BaseModel):
    """Resposta do buscador rápido de NCM monofásico."""

    query: str
    total_results: int
    results: list[NcmSearchResultItem]


class Anexo1PreviewResponse(BaseModel):
    """Preview matemático instantâneo da alíquota efetiva do Anexo I."""

    rbt12_cents: int
    bracket: int
    nominal_rate_bps: int
    deduction_cents: int
    effective_rate_bps: int
    effective_rate_str: str
    pis_share_bps: int
    cofins_share_bps: int
    icms_share_bps: int
    sublimite_icms_outside_das: bool
