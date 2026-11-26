"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  BadgeCheck,
  Ban,
  FileCheck2,
  Landmark,
  ShieldCheck,
} from "lucide-react";
import { EffectiveRateCard } from "@/components/EffectiveRateCard";
import { PaywallBlurTable } from "@/components/PaywallBlurTable";
import { PgdasQuadrosPreview } from "@/components/PgdasQuadrosPreview";
import {
  AUTH_EVENT_NAME,
  PublicAuditResponse,
  createCardCheckout,
  createPixCheckout,
  getPublicAudit,
  getStoredAuthSession,
  simulatePixConfirmation,
  updateAuditWhiteLabel,
} from "@/lib/api";
import { formatCentsToBrl, formatCnpj } from "@/lib/formatters";

export default function AuditDetailPage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";

  const [audit, setAudit] = useState<PublicAuditResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [unlocking, setUnlocking] = useState(false);
  const [cardLoading, setCardLoading] = useState(false);
  const [simulatingPix, setSimulatingPix] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [paymentError, setPaymentError] = useState<string | null>(null);

  const loadAudit = async () => {
    if (!token) return;
    try {
      setLoading(true);
      setErrorMsg(null);
      const data = await getPublicAudit(token);
      setAudit(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Falha ao carregar diagnóstico.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAudit();
    const handler = () => void loadAudit();
    window.addEventListener(AUTH_EVENT_NAME, handler);
    return () => window.removeEventListener(AUTH_EVENT_NAME, handler);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const auditUnlocked = audit?.is_unlocked ?? false;
  const auditPaymentStatus = audit?.payment_status ?? "";

  useEffect(() => {
    if (
      !token ||
      auditUnlocked ||
      (auditPaymentStatus !== "PENDING_PIX" && auditPaymentStatus !== "PENDING_CARD")
    ) {
      return;
    }
    let cancelled = false;
    const poll = async () => {
      try {
        const latest = await getPublicAudit(token);
        if (!cancelled) {
          setAudit(latest);
        }
      } catch {
        // Ignora falha transitória de rede durante polling
      }
    };
    const intervalId = window.setInterval(() => {
      void poll();
    }, 4000);
    return () => {
      cancelled = true;
      window.clearInterval(intervalId);
    };
  }, [token, auditUnlocked, auditPaymentStatus]);

  const handleCreateCheckout = async (
    provider: "MERCADOPAGO" = "MERCADOPAGO",
    customEmail?: string
  ) => {
    if (!token) return;
    try {
      setUnlocking(true);
      setPaymentError(null);
      const payerEmail =
        customEmail?.trim() || getStoredAuthSession()?.user.email;
      await createPixCheckout(token, provider, payerEmail);
      setAudit(await getPublicAudit(token));
    } catch (err) {
      setPaymentError(err instanceof Error ? err.message : "Erro ao gerar cobrança Pix.");
    } finally {
      setUnlocking(false);
    }
  };

  const handleCardCheckout = async (customEmail?: string) => {
    if (!token) return;
    try {
      setCardLoading(true);
      setPaymentError(null);
      const payerEmail =
        customEmail?.trim() || getStoredAuthSession()?.user.email;
      const res = await createCardCheckout(token, payerEmail);
      if (res.checkout_url) {
        window.location.href = res.checkout_url;
      }
    } catch (err) {
      setPaymentError(
        err instanceof Error ? err.message : "Erro ao iniciar checkout com cartão."
      );
    } finally {
      setCardLoading(false);
    }
  };

  const handleSimulatePixConfirm = async () => {
    if (!token) return;
    try {
      setSimulatingPix(true);
      setPaymentError(null);
      await simulatePixConfirmation(token);
      setAudit(await getPublicAudit(token));
    } catch (err) {
      setPaymentError(
        err instanceof Error ? err.message : "Erro ao simular confirmação Pix."
      );
    } finally {
      setSimulatingPix(false);
    }
  };

  const handleSaveWhiteLabel = async (firmName: string, firmCnpj: string) => {
    if (!token) return;
    await updateAuditWhiteLabel(token, { firm_name: firmName, firm_cnpj: firmCnpj });
    setAudit(await getPublicAudit(token));
  };

  if (loading) {
    return (
      <div className="rounded-md border border-zinc-200 bg-white p-10 text-center font-mono text-xs uppercase tracking-wider text-slate-600 shadow-2xs">
        Carregando auditoria fiscal determinística...
      </div>
    );
  }

  if (errorMsg || !audit) {
    return (
      <div className="space-y-4 rounded-md border border-rose-300/80 bg-rose-50/75 p-8 text-center">
        <p className="text-sm font-semibold text-rose-800">
          {errorMsg || "Auditoria não localizada."}
        </p>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-md bg-obsidian px-4 py-2 text-xs font-semibold text-ice"
        >
          <ArrowLeft className="h-4 w-4" />
          Voltar para o Diagnóstico
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Navegação e Cabeçalho */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link
            href="/"
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-700 hover:text-slate-900 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Voltar para Nova Auditoria / Carteira
          </Link>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-slate-900">
            {audit.company_name}
          </h1>
          <p className="font-mono text-xs text-slate-500">
            CNPJ: {formatCnpj(audit.cnpj)} • Protocolo: {audit.public_token}
          </p>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-sm border px-3 py-1 font-mono text-xs font-bold ${
            audit.is_unlocked
              ? "border-emerald-300/80 bg-emerald-50/75 text-emerald-800"
              : "border-amber-300/80 bg-amber-50/75 text-amber-800"
          }`}
        >
          <BadgeCheck className="h-4 w-4" />
          {audit.is_unlocked
            ? "Dossiê Completo Liberado"
            : "Diagnóstico Gratuito (Paywall Ativo)"}
        </span>
      </div>

      {/* Banner Superior de Alto Impacto — Sens Labs Obsidian */}
      <section className="relative rounded-md border border-steel/45 bg-obsidian p-6 text-ice shadow-md">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-titanium/65 to-transparent"
        />
        <div className="grid gap-6 lg:grid-cols-[1.2fr_1.8fr] lg:items-center">
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Total Líquido Atualizado a Recuperar (Principal + SELIC)
            </p>
            <p className="mt-2 font-mono text-4xl font-extrabold tracking-tight text-emerald-400 tabular-nums sm:text-5xl">
              {formatCentsToBrl(audit.total_recoverable_cents)}
            </p>
            <p className="mt-2 text-xs text-silver/80 tabular-nums">
              Principal pago a maior:{" "}
              <strong className="font-mono text-ice">
                {formatCentsToBrl(audit.total_principal_cents)}
              </strong>{" "}
              + SELIC estimada:{" "}
              <strong className="font-mono text-ice">
                {formatCentsToBrl(audit.total_selic_cents)}
              </strong>
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-md border border-steel/30 bg-graphite p-3.5">
              <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase text-titanium">
                <Landmark className="h-3.5 w-3.5 text-emerald-400" />
                PIS/COFINS Mono
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-ice">
                {formatCentsToBrl(
                  audit.pis_recoverable_cents + audit.cofins_recoverable_cents
                )}
              </p>
              <p className="font-mono text-[10px] text-silver/70 tabular-nums">
                PIS {formatCentsToBrl(audit.pis_recoverable_cents)}
              </p>
            </div>

            <div className="rounded-md border border-steel/30 bg-graphite p-3.5">
              <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase text-titanium">
                <ShieldCheck className="h-3.5 w-3.5 text-silver" />
                ICMS-ST Duplicado
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-ice">
                {formatCentsToBrl(audit.icms_st_recoverable_cents)}
              </p>
              <p className="font-mono text-[10px] text-silver/70">
                {audit.anexo_bracket === 6 ? "Sublimite (fora do DAS)" : "Exclusão LC 123"}
              </p>
            </div>

            <div className="rounded-md border border-steel/30 bg-graphite p-3.5">
              <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase text-titanium">
                <FileCheck2 className="h-3.5 w-3.5 text-emerald-400" />
                Alíquota Efetiva
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-ice">
                {audit.effective_rate_str}
              </p>
              <p className="font-mono text-[10px] text-silver/70 tabular-nums">
                {audit.invoices_processed} notas • {audit.items_processed} itens
              </p>
            </div>

            <div className="rounded-md border border-amber-500/35 bg-amber-950/35 p-3.5">
              <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase text-amber-200">
                <Ban className="h-3.5 w-3.5 text-amber-400" />
                Notas Canceladas
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-amber-300">
                {audit.cancelled_ignored_count} expurgadas
              </p>
              <p className="font-mono text-[10px] text-amber-100/80 tabular-nums">
                Eventos 110111 anulados
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Memória da Alíquota Efetiva do Anexo I */}
      <EffectiveRateCard
        rbt12Cents={audit.rbt12_cents}
        bracket={audit.anexo_bracket}
        nominalRateBps={audit.nominal_rate_bps}
        effectiveRateStr={audit.effective_rate_str}
        effectiveRateBps={audit.effective_rate_bps}
        pisShareBps={audit.pis_share_bps}
        cofinsShareBps={audit.cofins_share_bps}
        icmsShareBps={audit.icms_share_bps}
      />

      {/* Prova Matemática + Paywall Cavalo de Troia Server-Side */}
      <PaywallBlurTable
        publicToken={audit.public_token}
        isUnlocked={audit.is_unlocked}
        paymentStatus={audit.payment_status}
        externalChargeId={audit.external_charge_id}
        pixCopyPaste={audit.pix_copy_paste}
        pixQrBase64={audit.pix_qr_base64}
        paymentError={paymentError}
        whiteLabelFirmName={audit.white_label_firm_name}
        whiteLabelFirmCnpj={audit.white_label_firm_cnpj}
        unlockPriceCents={audit.unlock_price_cents}
        unlockedFindings={audit.sample_unlocked_findings}
        lockedPreview={audit.locked_findings_preview}
        totalFindingsCount={audit.total_findings_count}
        lockedCompetenciesCount={audit.locked_competencies_count}
        totalRecoverableCents={audit.total_recoverable_cents}
        onCreateCheckout={handleCreateCheckout}
        onCreateCardCheckout={handleCardCheckout}
        onSimulatePixConfirm={handleSimulatePixConfirm}
        onSaveWhiteLabel={handleSaveWhiteLabel}
        unlocking={unlocking}
        cardLoading={cardLoading}
        simulatingPix={simulatingPix}
      />

      {/* Quadros PGDAS-D Mês a Mês */}
      <PgdasQuadrosPreview
        isUnlocked={audit.is_unlocked}
        competencies={audit.competencies}
        lockedCompetenciesCount={audit.locked_competencies_count}
      />
    </div>
  );
}
