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
  createPixCheckout,
  getPublicAudit,
  getStoredAuthSession,
  simulatePixConfirmation,
  unlockPublicAudit,
  updateAuditWhiteLabel,
} from "@/lib/api";
import { formatCentsToBrl, formatCnpj } from "@/lib/formatters";

const isProduction = process.env.NEXT_PUBLIC_ENV === "production";

export default function AuditDetailPage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";

  const [audit, setAudit] = useState<PublicAuditResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [unlocking, setUnlocking] = useState(false);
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
    if (!token || auditUnlocked || auditPaymentStatus !== "PENDING_PIX") {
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
    provider: "MERCADOPAGO" | "ASAAS" | "STRIPE" = "MERCADOPAGO"
  ) => {
    if (!token) return;
    try {
      setUnlocking(true);
      setPaymentError(null);
      const payerEmail = getStoredAuthSession()?.user.email;
      await createPixCheckout(token, provider, payerEmail);
      setAudit(await getPublicAudit(token));
    } catch (err) {
      setPaymentError(err instanceof Error ? err.message : "Erro ao gerar cobrança Pix.");
    } finally {
      setUnlocking(false);
    }
  };

  const handleSimulatePix = async () => {
    if (!token || isProduction) return;
    try {
      setUnlocking(true);
      setPaymentError(null);
      await simulatePixConfirmation(token);
      setAudit(await getPublicAudit(token));
    } catch (err) {
      setPaymentError(err instanceof Error ? err.message : "Erro ao simular confirmação Pix.");
    } finally {
      setUnlocking(false);
    }
  };

  const handleSaveWhiteLabel = async (firmName: string, firmCnpj: string) => {
    if (!token) return;
    await updateAuditWhiteLabel(token, { firm_name: firmName, firm_cnpj: firmCnpj });
    setAudit(await getPublicAudit(token));
  };

  const handleUnlock = async (promoCode?: string) => {
    if (!token || isProduction) return;
    try {
      setUnlocking(true);
      setPaymentError(null);
      await unlockPublicAudit(token, promoCode);
      const updated = await getPublicAudit(token);
      setAudit(updated);
    } catch (err) {
      setPaymentError(err instanceof Error ? err.message : "Erro ao desbloquear dossiê.");
    } finally {
      setUnlocking(false);
    }
  };

  if (loading) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-600 shadow-sm">
        Carregando auditoria fiscal determinística...
      </div>
    );
  }

  if (errorMsg || !audit) {
    return (
      <div className="space-y-4 rounded-2xl border border-rose-200 bg-rose-50 p-8 text-center">
        <p className="text-sm font-semibold text-rose-800">
          {errorMsg || "Auditoria não localizada."}
        </p>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white"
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
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-700 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Voltar para Nova Auditoria / Carteira
          </Link>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            {audit.company_name}
          </h1>
          <p className="font-mono text-xs text-slate-500">
            CNPJ: {formatCnpj(audit.cnpj)} • Protocolo: {audit.public_token}
          </p>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-bold ${
            audit.is_unlocked
              ? "bg-emerald-100 text-emerald-800 ring-1 ring-emerald-300"
              : "bg-amber-100 text-amber-900 ring-1 ring-amber-300"
          }`}
        >
          <BadgeCheck className="h-4 w-4" />
          {audit.is_unlocked
            ? "Dossiê Completo Liberado"
            : "Diagnóstico Gratuito (Paywall Ativo)"}
        </span>
      </div>

      {/* Banner Superior de Alto Impacto */}
      <section className="rounded-2xl border border-emerald-500/30 bg-slate-900 p-6 text-white shadow-md">
        <div className="grid gap-6 lg:grid-cols-[1.2fr_1.8fr] lg:items-center">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Total Líquido Atualizado a Recuperar (Principal + SELIC)
            </p>
            <p className="mt-2 font-mono text-4xl font-extrabold tracking-tight text-emerald-400 tabular-nums sm:text-5xl">
              {formatCentsToBrl(audit.total_recoverable_cents)}
            </p>
            <p className="mt-2 text-xs text-slate-300 tabular-nums">
              Principal pago a maior:{" "}
              <strong className="font-mono text-white">
                {formatCentsToBrl(audit.total_principal_cents)}
              </strong>{" "}
              + SELIC estimada:{" "}
              <strong className="font-mono text-white">
                {formatCentsToBrl(audit.total_selic_cents)}
              </strong>
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl bg-white/10 p-3.5 backdrop-blur">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-300">
                <Landmark className="h-3.5 w-3.5 text-emerald-400" />
                PIS/COFINS Mono
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-white">
                {formatCentsToBrl(
                  audit.pis_recoverable_cents + audit.cofins_recoverable_cents
                )}
              </p>
              <p className="text-[10px] text-slate-400 tabular-nums">
                PIS {formatCentsToBrl(audit.pis_recoverable_cents)}
              </p>
            </div>

            <div className="rounded-xl bg-white/10 p-3.5 backdrop-blur">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-300">
                <ShieldCheck className="h-3.5 w-3.5 text-indigo-300" />
                ICMS-ST Duplicado
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-white">
                {formatCentsToBrl(audit.icms_st_recoverable_cents)}
              </p>
              <p className="text-[10px] text-slate-400">
                {audit.anexo_bracket === 6 ? "Sublimite (fora do DAS)" : "Exclusão LC 123"}
              </p>
            </div>

            <div className="rounded-xl bg-white/10 p-3.5 backdrop-blur">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase text-slate-300">
                <FileCheck2 className="h-3.5 w-3.5 text-emerald-400" />
                Alíquota Efetiva
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-white">
                {audit.effective_rate_str}
              </p>
              <p className="text-[10px] text-slate-400 tabular-nums">
                {audit.invoices_processed} notas • {audit.items_processed} itens
              </p>
            </div>

            <div className="rounded-xl bg-amber-500/15 p-3.5 ring-1 ring-amber-400/30">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase text-amber-200">
                <Ban className="h-3.5 w-3.5 text-amber-400" />
                Notas Canceladas
              </div>
              <p className="mt-1.5 font-mono text-lg font-bold tabular-nums text-amber-300">
                {audit.cancelled_ignored_count} expurgadas
              </p>
              <p className="text-[10px] text-amber-100/80 tabular-nums">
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
        onSimulatePix={handleSimulatePix}
        onUnlock={handleUnlock}
        onSaveWhiteLabel={handleSaveWhiteLabel}
        unlocking={unlocking}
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
