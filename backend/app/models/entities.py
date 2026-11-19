"""Entidades SQLModel para persistência determinística em centavos inteiros."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import BigInteger, Column, Text
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AccountingTenant(SQLModel, table=True):
    """Escritório contábil / tenant multi-empresa isolado por tenant_id."""

    __tablename__ = "accounting_tenants"

    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True, max_length=64)
    firm_name: str = Field(max_length=200)
    firm_cnpj: str = Field(default="", index=True, max_length=14)
    plan_status: str = Field(default="TRIAL", max_length=32)  # TRIAL | PAID
    created_at: datetime = Field(default_factory=_utcnow)


class TenantUser(SQLModel, table=True):
    """Usuário autenticado vinculado a um escritório contábil."""

    __tablename__ = "tenant_users"

    id: Optional[int] = Field(default=None, primary_key=True)
    tenant_id: int = Field(foreign_key="accounting_tenants.id", index=True)
    email: str = Field(index=True, unique=True, max_length=200)
    full_name: str = Field(max_length=200)
    password_hash: str = Field(max_length=255)
    role: str = Field(default="PARTNER", max_length=32)
    created_at: datetime = Field(default_factory=_utcnow)


class NcmTaxRule(SQLModel, table=True):
    """Regra tributária federal de NCM Monofásico armazenada no banco."""

    __tablename__ = "ncm_tax_rules"

    id: Optional[int] = Field(default=None, primary_key=True)
    ncm_prefix: str = Field(index=True, unique=True, max_length=8)
    match_type: str = Field(max_length=16)
    excluded_ncms_csv: str = Field(default="")
    sector: str = Field(index=True, max_length=64)
    sector_label: str = Field(max_length=120)
    description: str = Field(max_length=400)
    legal_basis: str = Field(max_length=255)
    notes: str = Field(default="")


class AuditCase(SQLModel, table=True):
    """Caso de auditoria fiscal (lote ZIP/XML de uma empresa do Simples Nacional)."""

    __tablename__ = "audit_cases"

    id: Optional[int] = Field(default=None, primary_key=True)
    tenant_id: Optional[int] = Field(default=None, foreign_key="accounting_tenants.id", index=True)
    public_token: str = Field(index=True, unique=True, max_length=64)
    company_name: str = Field(max_length=200)
    cnpj: str = Field(index=True, max_length=14)
    rbt12_cents: int = Field(sa_column=Column(BigInteger, nullable=False))
    anexo_bracket: int = Field(default=1)
    nominal_rate_bps: int = Field(default=0)
    effective_rate_bps: int = Field(default=0)
    effective_rate_str: str = Field(default="0.0000%", max_length=32)
    pis_share_bps: int = Field(default=0)
    cofins_share_bps: int = Field(default=0)
    icms_share_bps: int = Field(default=0)
    already_segregated_pis_cofins: bool = Field(default=False)
    already_segregated_icms_st: bool = Field(default=False)

    total_commercial_revenue_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_das_original_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_das_rectified_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    pis_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    cofins_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    icms_st_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_principal_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_selic_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))

    invoices_processed: int = Field(default=0)
    items_processed: int = Field(default=0)
    cancelled_ignored_count: int = Field(default=0)
    duplicate_ignored_count: int = Field(default=0)
    non_commercial_items_ignored_count: int = Field(default=0)

    unlock_price_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=29700))
    is_unlocked: bool = Field(default=False, index=True)
    payment_status: str = Field(default="LOCKED", index=True, max_length=24)  # LOCKED | PENDING_PIX | PAID
    payment_provider: Optional[str] = Field(default=None, max_length=32)
    external_charge_id: Optional[str] = Field(default=None, index=True, max_length=96)
    pix_copy_paste: Optional[str] = Field(default=None, max_length=512)
    pix_qr_base64: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    checkout_attempts: int = Field(default=0)
    white_label_firm_name: Optional[str] = Field(default=None, max_length=200)
    white_label_firm_cnpj: Optional[str] = Field(default=None, max_length=14)
    unlock_channel: Optional[str] = Field(default=None, max_length=64)
    unlocked_at: Optional[datetime] = Field(default=None)
    source_label: str = Field(default="upload", max_length=120)
    created_at: datetime = Field(default_factory=_utcnow)


class CompetencySummary(SQLModel, table=True):
    """Totais segregados PGDAS-D e créditos por competência AAAA-MM."""

    __tablename__ = "competency_summaries"

    id: Optional[int] = Field(default=None, primary_key=True)
    audit_case_id: int = Field(foreign_key="audit_cases.id", index=True)
    competency: str = Field(index=True, max_length=7)
    revenue_normal_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    revenue_mono_only_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    revenue_st_only_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    revenue_mono_and_st_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_commercial_revenue_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    monofasico_eligible_base_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    icms_st_eligible_base_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    das_original_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    das_rectified_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    pis_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    cofins_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    icms_st_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    principal_recoverable_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    selic_factor_bps: int = Field(default=0)
    selic_interest_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    total_updated_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    invoices_count: int = Field(default=0)
    items_count: int = Field(default=0)


class AuditedInvoice(SQLModel, table=True):
    """Documento fiscal NF-e (55) ou NFC-e (65) ativo e auditado."""

    __tablename__ = "audited_invoices"

    id: Optional[int] = Field(default=None, primary_key=True)
    audit_case_id: int = Field(foreign_key="audit_cases.id", index=True)
    access_key: str = Field(index=True, max_length=44)
    model: str = Field(max_length=2)
    invoice_number: str = Field(max_length=16)
    series: str = Field(max_length=6)
    issue_date: str = Field(max_length=10)
    competency: str = Field(index=True, max_length=7)
    total_vnf_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    commercial_revenue_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))


class AuditedSaleItem(SQLModel, table=True):
    """Item comercial de venda (<det>) auditado dentro de uma NF-e/NFC-e."""

    __tablename__ = "audited_sale_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    audit_case_id: int = Field(foreign_key="audit_cases.id", index=True)
    audited_invoice_id: int = Field(foreign_key="audited_invoices.id", index=True)
    access_key: str = Field(index=True, max_length=44)
    invoice_number: str = Field(max_length=16)
    issue_date: str = Field(max_length=10)
    competency: str = Field(index=True, max_length=7)
    item_number: int = Field(default=1)
    product_code: str = Field(max_length=60)
    product_description: str = Field(max_length=255)
    ncm: str = Field(index=True, max_length=8)
    cfop: str = Field(max_length=4)
    csosn: str = Field(default="", max_length=4)
    cst_icms: str = Field(default="", max_length=4)
    net_revenue_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    is_monofasico: bool = Field(default=False)
    is_icms_st: bool = Field(default=False)
    is_monofasico_eligible: bool = Field(default=False)
    is_icms_st_eligible: bool = Field(default=False)
    pgdas_bucket: str = Field(max_length=16)
    sector: str = Field(max_length=120)
    legal_basis: str = Field(max_length=255)
    estimated_pis_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    estimated_cofins_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    estimated_icms_st_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
    estimated_total_credit_cents: int = Field(sa_column=Column(BigInteger, nullable=False, default=0))
