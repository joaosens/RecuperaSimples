"use client";

import { useEffect, useState } from "react";
import QRCode from "qrcode";
import {
  Building2,
  Check,
  CheckCircle2,
  Copy,
  CreditCard,
  FileSpreadsheet,
  FileText,
  Loader2,
  Lock,
  QrCode,
  ShieldCheck,
} from "lucide-react";
import {
  LockedNcmFindingPreview,
  UnlockedNcmFinding,
  downloadProtectedFile,
  getExportPdfUrl,
  getExportXlsxUrl,
  getStoredAuthSession,
} from "@/lib/api";
import { formatCentsToBrl, formatCnpj, formatNcm } from "@/lib/formatters";

interface PaywallBlurTableProps {
  publicToken: string;
  isUnlocked: boolean;
  paymentStatus: string;
  externalChargeId: string | null;
  pixCopyPaste: string | null;
  pixQrBase64: string | null;
  paymentError?: string | null;
  whiteLabelFirmName: string | null;
  whiteLabelFirmCnpj: string | null;
  unlockPriceCents: number;
  unlockedFindings: UnlockedNcmFinding[];
  lockedPreview: LockedNcmFindingPreview[];
  totalFindingsCount: number;
  lockedCompetenciesCount: number;
  totalRecoverableCents: number;
  onCreateCheckout: (provider: "MERCADOPAGO", payerEmail?: string) => Promise<void>;
  onCreateCardCheckout: (payerEmail?: string) => Promise<void>;
  onSimulatePixConfirm?: () => Promise<void>;
  onSaveWhiteLabel: (firmName: string, firmCnpj: string) => Promise<void>;
  unlocking: boolean;
  cardLoading?: boolean;
  simulatingPix?: boolean;
}

export function PaywallBlurTable({
  publicToken,
  isUnlocked,
  paymentStatus,
  externalChargeId,
  pixCopyPaste,
  pixQrBase64,
  paymentError,
  whiteLabelFirmName,
  whiteLabelFirmCnpj,
  unlockPriceCents,
  unlockedFindings,
  lockedPreview,
  totalFindingsCount,
  lockedCompetenciesCount,
  totalRecoverableCents,
  onCreateCheckout,
  onCreateCardCheckout,
  onSimulatePixConfirm,
  onSaveWhiteLabel,
  unlocking,
  cardLoading = false,
  simulatingPix = false,
}: PaywallBlurTableProps) {
  const [wlName, setWlName] = useState(whiteLabelFirmName || "");
  const [wlCnpj, setWlCnpj] = useState(
    whiteLabelFirmCnpj ? formatCnpj(whiteLabelFirmCnpj) : ""
  );
  const [payerEmail, setPayerEmail] = useState("");
  const [isLocalHost, setIsLocalHost] = useState(false);
  const [downloadErr, setDownloadErr] = useState<string | null>(null);
  const [savingWl, setSavingWl] = useState(false);
  const [copiedPix, setCopiedPix] = useState(false);
  const [generatedQrDataUrl, setGeneratedQrDataUrl] = useState<string | null>(null);

  const handleCopyPix = async () => {
    if (!pixCopyPaste) return;
    try {
      await navigator.clipboard.writeText(pixCopyPaste);
      setCopiedPix(true);
      window.setTimeout(() => setCopiedPix(false), 2000);
    } catch {
      // ignore clipboard errors
    }
  };

  useEffect(() => {
    const sess = getStoredAuthSession();
    setWlName(whiteLabelFirmName || sess?.tenant.firm_name || "");
    const rawCnpj = whiteLabelFirmCnpj || sess?.tenant.firm_cnpj || "";
    setWlCnpj(rawCnpj ? formatCnpj(rawCnpj) : "");
    setPayerEmail((prev) => prev || sess?.user.email || "");
    if (typeof window !== "undefined") {
      const host = window.location.hostname;
      setIsLocalHost(host === "localhost" || host === "127.0.0.1");
    }
  }, [whiteLabelFirmName, whiteLabelFirmCnpj]);

  useEffect(() => {
    if (!pixCopyPaste || pixQrBase64) {
      setGeneratedQrDataUrl(null);
      return;
    }
    let active = true;
    QRCode.toDataURL(pixCopyPaste, {
      width: 220,
      margin: 2,
      errorCorrectionLevel: "M",
    })
      .then((url) => {
        if (active) setGeneratedQrDataUrl(url);
      })
      .catch(() => {
        if (active) setGeneratedQrDataUrl(null);
      });
    return () => {
      active = false;
    };
  }, [pixCopyPaste, pixQrBase64]);

  const effectiveQrSrc = pixQrBase64
    ? pixQrBase64.startsWith("data:")
      ? pixQrBase64
      : `data:image/png;base64,${pixQrBase64}`
    : generatedQrDataUrl;

  const handleDownload = async (kind: "xlsx" | "pdf") => {
    setDownloadErr(null);
    try {
      if (kind === "xlsx") {
        await downloadProtectedFile(
          getExportXlsxUrl(publicToken),
          `PGDAS_Retificacao_${publicToken}.xlsx`
        );
      } else {
        await downloadProtectedFile(
          getExportPdfUrl(publicToken, wlName, wlCnpj),
          `Parecer_Tecnico_${publicToken}.pdf`
        );
      }
    } catch (err) {
      setDownloadErr(err instanceof Error ? err.message : "Erro ao baixar arquivo.");
    }
  };

  const handleSaveWl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!wlName.trim() || !wlCnpj.trim()) return;
    setDownloadErr(null);
    try {
      setSavingWl(true);
      await onSaveWhiteLabel(wlName.trim(), wlCnpj.trim());
    } catch (err) {
      setDownloadErr(err instanceof Error ? err.message : "Erro ao salvar White-Label.");
    } finally {
      setSavingWl(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Prova Matemática Aberta + Linhas Mascaradas pelo Servidor */}
      <div className="overflow-hidden rounded-md border border-zinc-200 bg-white shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-steel/35 bg-obsidian px-5 py-4 text-ice">
          <div>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-emerald-400" />
              <h2 className="font-display text-base font-bold">
                {isUnlocked
                  ? `Dossiê NCM Completo Liberado (${totalFindingsCount} grupos auditados — ${paymentStatus})`
                  : `Prova Matemática Aberta (2 de ${totalFindingsCount} grupos de NCM liberados para conferência)`}
              </h2>
            </div>
            <p className="mt-1 text-xs text-silver/75">
              {isUnlocked
                ? "Todos os códigos NCM, bases legais e downloads White-Label estão ativos."
                : "Confira os 2 primeiros achados na calculadora. Os demais itens permanecem protegidos no servidor (HTTP 402) até confirmação do pagamento."}
            </p>
          </div>

          {isUnlocked && (
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => void handleDownload("xlsx")}
                className="inline-flex items-center gap-1.5 rounded-md bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white shadow-2xs transition hover:bg-emerald-700"
              >
                <FileSpreadsheet className="h-4 w-4" />
                Baixar Planilha PGDAS-D (.XLSX)
              </button>
              <button
                type="button"
                onClick={() => void handleDownload("pdf")}
                className="inline-flex items-center gap-1.5 rounded-md border border-steel/40 bg-graphite px-3.5 py-2 text-xs font-bold text-ice shadow-2xs transition hover:bg-elevated"
              >
                <FileText className="h-4 w-4 text-titanium" />
                Baixar Dossiê White-Label (.PDF)
              </button>
            </div>
          )}
        </div>

        {isUnlocked && (
          <form
            onSubmit={handleSaveWl}
            className="flex flex-wrap items-end gap-3 border-b border-zinc-200 bg-zinc-100/80 px-5 py-3"
          >
            <div className="flex items-center gap-1.5 font-mono text-xs font-bold text-slate-900">
              <Building2 className="h-4 w-4 text-slate-700" />
              White-Label PDF:
            </div>
            <div className="min-w-[200px] flex-1">
              <label className="block font-mono text-[10px] font-semibold uppercase text-slate-600">
                Nome do Escritório Contábil
              </label>
              <input
                type="text"
                value={wlName}
                onChange={(e) => setWlName(e.target.value)}
                placeholder="Nome do Escritório Contábil"
                className="mt-0.5 w-full rounded-md border border-zinc-300 bg-white px-2.5 py-1 text-xs text-slate-900"
              />
            </div>
            <div className="w-44">
              <label className="block font-mono text-[10px] font-semibold uppercase text-slate-600">
                CNPJ do Escritório
              </label>
              <input
                type="text"
                value={wlCnpj}
                onChange={(e) => setWlCnpj(e.target.value)}
                placeholder="00.000.000/0001-00"
                className="mt-0.5 w-full rounded-md border border-zinc-300 bg-white px-2.5 py-1 font-mono text-xs text-slate-900"
              />
            </div>
            <button
              type="submit"
              disabled={savingWl}
              className="rounded-md bg-obsidian px-3 py-1.5 text-xs font-bold text-ice hover:bg-graphite disabled:opacity-60"
            >
              {savingWl ? "Salvando..." : "Aplicar no PDF"}
            </button>
          </form>
        )}

        {downloadErr && (
          <div className="border-b border-rose-300/80 bg-rose-50/75 px-5 py-2.5 text-xs font-semibold text-rose-800">
            {downloadErr}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-zinc-200 text-sm">
            <thead className="bg-zinc-100/90 text-left font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
              <tr>
                <th className="px-4 py-3">NCM</th>
                <th className="px-4 py-3">Produto / Amostra XML</th>
                <th className="px-4 py-3">Enquadramento Legal</th>
                <th className="px-4 py-3 text-right">Vendas Auditadas</th>
                <th className="px-4 py-3 text-right">PIS / COFINS</th>
                <th className="px-4 py-3 text-right">ICMS-ST</th>
                <th className="px-4 py-3 text-right">Crédito Apurado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100 bg-white">
              {unlockedFindings.map((f) => (
                <tr key={f.ncm_code} className="hover:bg-emerald-50/30">
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-bold text-slate-900 tabular-nums">
                    {formatNcm(f.ncm_code)}
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900">{f.product_sample}</div>
                    <div className="text-xs text-slate-500">
                      {f.sector_label} • {f.items_count} {f.items_count === 1 ? "item" : "itens"}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-700">
                    <span className="inline-flex items-center gap-1 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2 py-0.5 font-mono text-[11px] font-medium text-emerald-800">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {f.legal_basis}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                    {formatCentsToBrl(f.audited_revenue_cents)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                    {formatCentsToBrl(f.pis_recoverable_cents + f.cofins_recoverable_cents)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                    {formatCentsToBrl(f.icms_st_recoverable_cents)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold tabular-nums text-emerald-800">
                    {formatCentsToBrl(f.total_credit_cents)}
                  </td>
                </tr>
              ))}

              {/* Linhas realmente mascaradas pelo servidor quando payment_status != PAID */}
              {!isUnlocked &&
                lockedPreview.map((item, idx) => (
                  <tr
                    key={`locked-${idx}`}
                    className="select-none bg-slate-50/80 text-slate-400"
                  >
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-semibold blur-[2px]">
                      {item.formatted_ncm}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5 text-xs font-medium text-slate-500">
                        <Lock className="h-3.5 w-3.5 text-amber-700" />
                        <span>{item.product_sample}</span>
                      </div>
                      <div className="text-[11px] text-slate-400">
                        Setor: {item.sector_hint} • {item.items_count} itens no lote
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs blur-[3px]">Lei Federal Monofásica</td>
                    <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums blur-[4px]">
                      R$ **.***,**
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums blur-[4px]">
                      R$ ***,**
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums blur-[4px]">
                      R$ ***,**
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold tabular-nums blur-[4px]">
                      R$ ***,**
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Zona de Conversão Self-Serve — Sens Labs Obsidian Gate */}
      {!isUnlocked && (
        <div className="relative rounded-md border border-steel/45 bg-obsidian p-6 text-ice shadow-xl">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-titanium/65 to-transparent"
          />
          <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr] lg:items-center">
            <div className="space-y-3">
              <span className="inline-flex items-center gap-1.5 rounded-sm border border-steel/35 bg-graphite px-3 py-1 font-mono text-[11px] font-semibold text-silver">
                <Lock className="h-3.5 w-3.5 text-amber-400" />
                Status: {paymentStatus} • {lockedPreview.length} grupos NCM + {lockedCompetenciesCount} competências bloqueadas (HTTP 402)
              </span>
              <h3 className="font-display text-xl font-bold tracking-tight text-ice sm:text-2xl">
                Desbloquear Dossiê Completo &amp; White-Label PDF
              </h3>
              <p className="text-sm leading-relaxed text-silver/80">
                Você já comprovou o crédito total de{" "}
                <span className="font-mono font-bold text-emerald-400 tabular-nums">
                  {formatCentsToBrl(totalRecoverableCents)}
                </span>{" "}
                nos 2 itens abertos. Conclua o pagamento via Pix ou Cartão de Crédito para liberar imediatamente:
              </p>
              <ul className="grid gap-2 text-xs text-silver sm:grid-cols-2">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                  Planilha .XLSX com os 4 baldes exatos do PGDAS-D mês a mês
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                  Parecer Técnico White-Label (.PDF) com seu Nome &amp; CNPJ
                </li>
              </ul>
            </div>

            <div className="rounded-md border border-zinc-200 bg-white p-5 text-slate-900 shadow-md">
              <div className="flex items-center justify-between border-b border-zinc-200 pb-3">
                <div>
                  <div className="flex items-center gap-1.5">
                    <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Taxa Única do Dossiê
                    </p>
                    <span className="rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-1.5 py-0.5 font-mono text-[9px] font-bold uppercase text-emerald-800">
                      Mercado Pago
                    </span>
                  </div>
                  <p className="font-mono text-2xl font-extrabold tabular-nums text-slate-900">
                    {formatCentsToBrl(unlockPriceCents)}
                  </p>
                  <p className="mt-0.5 font-mono text-[10px] text-emerald-800">
                    Retorno auditado: {formatCentsToBrl(totalRecoverableCents)}
                  </p>
                </div>
                <div className="flex h-12 w-12 items-center justify-center rounded-md border border-zinc-200 bg-zinc-100">
                  <QrCode className="h-7 w-7 text-slate-800" />
                </div>
              </div>

              <div className="mt-3 space-y-2.5">
                {paymentError && (
                  <div className="rounded-md border border-rose-300/80 bg-rose-50/75 px-3 py-2 text-xs font-semibold text-rose-800">
                    {paymentError}
                  </div>
                )}

                <div>
                  <label className="block font-mono text-[10px] font-semibold uppercase tracking-wider text-slate-600">
                    E-mail para comprovante Mercado Pago (opcional)
                  </label>
                  <input
                    type="email"
                    value={payerEmail}
                    onChange={(e) => setPayerEmail(e.target.value)}
                    placeholder="financeiro@escritorio.com.br"
                    className="mt-1 w-full rounded-md border border-zinc-300 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-900 focus:border-obsidian focus:bg-white focus:outline-none"
                  />
                </div>

                {pixCopyPaste ? (
                  <div className="space-y-2.5 rounded-md border border-zinc-300 bg-zinc-100/70 p-3 text-[11px]">
                    <p className="font-mono font-bold text-slate-900">
                      Pix Gerado ({externalChargeId})
                    </p>
                    <div className="flex justify-center">
                      {effectiveQrSrc ? (
                        /* eslint-disable-next-line @next/next/no-img-element */
                        <img
                          src={effectiveQrSrc}
                          alt="QR Code Pix"
                          className="h-44 w-44 rounded-md border border-zinc-200 bg-white p-1.5"
                        />
                      ) : (
                        <div className="flex h-44 w-44 items-center justify-center rounded-md border border-zinc-200 bg-white text-slate-400">
                          <Loader2 className="h-6 w-6 animate-spin" />
                        </div>
                      )}
                    </div>
                    <p className="break-all rounded-sm border border-zinc-200 bg-white p-2 font-mono text-[10px] text-slate-700">
                      {pixCopyPaste}
                    </p>
                    <button
                      type="button"
                      onClick={() => void handleCopyPix()}
                      className="flex w-full items-center justify-center gap-1.5 rounded-md bg-obsidian px-3 py-2 text-xs font-bold text-ice transition hover:bg-graphite"
                    >
                      {copiedPix ? (
                        <>
                          <Check className="h-3.5 w-3.5" />
                          Copiado!
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" />
                          Copiar Pix Copia e Cola
                        </>
                      )}
                    </button>
                    {paymentStatus === "PENDING_PIX" && (
                      <p className="flex items-center justify-center gap-1.5 text-[11px] font-medium text-slate-700">
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Aguardando confirmação automática do pagamento Pix...
                      </p>
                    )}
                    {isLocalHost && onSimulatePixConfirm && (
                      <button
                        type="button"
                        disabled={simulatingPix}
                        onClick={() => void onSimulatePixConfirm()}
                        className="flex w-full items-center justify-center gap-1.5 rounded-md border border-emerald-300/80 bg-emerald-50/75 px-3 py-2 text-[11px] font-bold text-emerald-800 transition hover:bg-emerald-100 disabled:opacity-60"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {simulatingPix
                          ? "Confirmando Pix local..."
                          : "Já Paguei / Simular Confirmação Pix (Ambiente Local)"}
                      </button>
                    )}
                  </div>
                ) : (
                  <button
                    type="button"
                    disabled={unlocking || cardLoading || simulatingPix}
                    onClick={() => void onCreateCheckout("MERCADOPAGO", payerEmail)}
                    className="flex w-full items-center justify-center gap-2 rounded-md bg-emerald-700 px-4 py-2.5 text-sm font-bold text-white shadow-2xs transition hover:bg-emerald-800 disabled:opacity-60"
                  >
                    <QrCode className="h-4 w-4" />
                    {unlocking ? "Gerando QR Code Pix..." : "Gerar QR Code Pix Instantâneo (Mercado Pago)"}
                  </button>
                )}

                <div className="relative flex items-center py-0.5">
                  <div className="flex-grow border-t border-zinc-200" />
                  <span className="mx-2 shrink-0 font-mono text-[10px] font-semibold uppercase text-slate-400">
                    ou
                  </span>
                  <div className="flex-grow border-t border-zinc-200" />
                </div>

                <button
                  type="button"
                  disabled={cardLoading || unlocking || simulatingPix}
                  onClick={() => void onCreateCardCheckout(payerEmail)}
                  className="flex w-full items-center justify-center gap-2 rounded-md border border-zinc-300 bg-zinc-100 px-3 py-2 text-xs font-bold text-slate-800 transition hover:bg-zinc-200 disabled:opacity-60"
                >
                  <CreditCard className="h-4 w-4 text-slate-700" />
                  {cardLoading
                    ? "Redirecionando ao Mercado Pago..."
                    : "Pagar com Cartão de Crédito em até 12x (Checkout Pro)"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
