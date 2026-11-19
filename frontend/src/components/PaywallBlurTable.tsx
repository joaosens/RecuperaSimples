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
  onCreateCheckout: (provider: "MERCADOPAGO" | "ASAAS" | "STRIPE") => Promise<void>;
  onCreateCardCheckout: () => Promise<void>;
  onSaveWhiteLabel: (firmName: string, firmCnpj: string) => Promise<void>;
  unlocking: boolean;
  cardLoading?: boolean;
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
  onSaveWhiteLabel,
  unlocking,
  cardLoading = false,
}: PaywallBlurTableProps) {
  const [wlName, setWlName] = useState(whiteLabelFirmName || "");
  const [wlCnpj, setWlCnpj] = useState(
    whiteLabelFirmCnpj ? formatCnpj(whiteLabelFirmCnpj) : ""
  );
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
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-900 px-5 py-4 text-white">
          <div>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-emerald-400" />
              <h2 className="text-base font-bold">
                {isUnlocked
                  ? `Dossiê NCM Completo Liberado (${totalFindingsCount} grupos auditados — ${paymentStatus})`
                  : `Prova Matemática Aberta (2 de ${totalFindingsCount} grupos de NCM liberados para conferência)`}
              </h2>
            </div>
            <p className="mt-1 text-xs text-slate-300">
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
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3.5 py-2 text-xs font-bold text-slate-950 shadow-sm transition hover:bg-emerald-400"
              >
                <FileSpreadsheet className="h-4 w-4" />
                Baixar Planilha PGDAS-D (.XLSX)
              </button>
              <button
                type="button"
                onClick={() => void handleDownload("pdf")}
                className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3.5 py-2 text-xs font-bold text-slate-900 shadow-sm transition hover:bg-slate-100"
              >
                <FileText className="h-4 w-4 text-indigo-700" />
                Baixar Dossiê White-Label (.PDF)
              </button>
            </div>
          )}
        </div>

        {isUnlocked && (
          <form
            onSubmit={handleSaveWl}
            className="flex flex-wrap items-end gap-3 border-b border-slate-200 bg-indigo-50/50 px-5 py-3"
          >
            <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-950">
              <Building2 className="h-4 w-4 text-indigo-700" />
              White-Label PDF:
            </div>
            <div className="min-w-[200px] flex-1">
              <label className="block text-[10px] font-semibold uppercase text-slate-600">
                Nome do Escritório Contábil
              </label>
              <input
                type="text"
                value={wlName}
                onChange={(e) => setWlName(e.target.value)}
                placeholder="Nome do Escritório Contábil"
                className="mt-0.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-900"
              />
            </div>
            <div className="w-44">
              <label className="block text-[10px] font-semibold uppercase text-slate-600">
                CNPJ do Escritório
              </label>
              <input
                type="text"
                value={wlCnpj}
                onChange={(e) => setWlCnpj(e.target.value)}
                placeholder="00.000.000/0001-00"
                className="mt-0.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1 font-mono text-xs text-slate-900"
              />
            </div>
            <button
              type="submit"
              disabled={savingWl}
              className="rounded-md bg-indigo-700 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-600 disabled:opacity-60"
            >
              {savingWl ? "Salvando..." : "Aplicar no PDF"}
            </button>
          </form>
        )}

        {downloadErr && (
          <div className="border-b border-rose-200 bg-rose-50 px-5 py-2.5 text-xs font-semibold text-rose-800">
            {downloadErr}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-600">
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
            <tbody className="divide-y divide-slate-100 bg-white">
              {unlockedFindings.map((f) => (
                <tr key={f.ncm_code} className="hover:bg-emerald-50/30">
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-bold text-indigo-900 tabular-nums">
                    {formatNcm(f.ncm_code)}
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900">{f.product_sample}</div>
                    <div className="text-xs text-slate-500">
                      {f.sector_label} • {f.items_count} {f.items_count === 1 ? "item" : "itens"}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-700">
                    <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-0.5 font-medium text-emerald-800 ring-1 ring-emerald-200">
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
                  <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold tabular-nums text-emerald-700">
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
                        <Lock className="h-3.5 w-3.5 text-amber-600" />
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

      {/* Zona de Conversão Self-Serve (Pix Mercado Pago + Cartão de Crédito) */}
      {!isUnlocked && (
        <div className="rounded-2xl border-2 border-emerald-500/40 bg-gradient-to-br from-slate-900 via-slate-900 to-indigo-950 p-6 text-white shadow-lg">
          <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr] lg:items-center">
            <div className="space-y-3">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-3 py-1 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-400/40">
                <Lock className="h-3.5 w-3.5" />
                Status: {paymentStatus} • {lockedPreview.length} grupos NCM + {lockedCompetenciesCount} competências bloqueadas (HTTP 402)
              </span>
              <h3 className="text-xl font-bold tracking-tight sm:text-2xl">
                Desbloquear Dossiê Completo &amp; White-Label PDF
              </h3>
              <p className="text-sm leading-relaxed text-slate-300">
                Você já comprovou o crédito total de{" "}
                <span className="font-mono font-bold text-emerald-400 tabular-nums">
                  {formatCentsToBrl(totalRecoverableCents)}
                </span>{" "}
                nos 2 itens abertos. Conclua o pagamento via Pix ou Cartão de Crédito para liberar imediatamente:
              </p>
              <ul className="grid gap-2 text-xs text-slate-200 sm:grid-cols-2">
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

            <div className="rounded-xl bg-white p-5 text-slate-900 shadow-md">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Taxa Única do Dossiê
                  </p>
                  <p className="font-mono text-2xl font-extrabold tabular-nums text-slate-900">
                    {formatCentsToBrl(unlockPriceCents)}
                  </p>
                </div>
                <div className="flex h-12 w-12 items-center justify-center rounded-lg border border-slate-200 bg-slate-50">
                  <QrCode className="h-7 w-7 text-slate-800" />
                </div>
              </div>

              <div className="mt-3 space-y-2.5">
                {paymentError && (
                  <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-800">
                    {paymentError}
                  </div>
                )}

                {pixCopyPaste ? (
                  <div className="space-y-2.5 rounded-lg border border-indigo-200 bg-indigo-50 p-3 text-[11px]">
                    <p className="font-bold text-indigo-900">
                      Pix Gerado ({externalChargeId})
                    </p>
                    <div className="flex justify-center">
                      {effectiveQrSrc ? (
                        /* eslint-disable-next-line @next/next/no-img-element */
                        <img
                          src={effectiveQrSrc}
                          alt="QR Code Pix"
                          className="h-44 w-44 rounded-lg border border-slate-200 bg-white p-1.5"
                        />
                      ) : (
                        <div className="flex h-44 w-44 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-400">
                          <Loader2 className="h-6 w-6 animate-spin" />
                        </div>
                      )}
                    </div>
                    <p className="break-all rounded border border-indigo-100 bg-white p-2 font-mono text-[10px] text-slate-700">
                      {pixCopyPaste}
                    </p>
                    <button
                      type="button"
                      onClick={() => void handleCopyPix()}
                      className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-700 px-3 py-2 text-xs font-bold text-white transition hover:bg-indigo-600"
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
                      <p className="flex items-center justify-center gap-1.5 text-[11px] font-medium text-indigo-800">
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Aguardando confirmação automática do pagamento Pix...
                      </p>
                    )}
                  </div>
                ) : (
                  <button
                    type="button"
                    disabled={unlocking || cardLoading}
                    onClick={() => void onCreateCheckout("MERCADOPAGO")}
                    className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-emerald-500 disabled:opacity-60"
                  >
                    <QrCode className="h-4 w-4" />
                    {unlocking ? "Gerando QR Code Pix..." : "Gerar QR Code Pix (Mercado Pago)"}
                  </button>
                )}

                <div className="relative flex items-center py-0.5">
                  <div className="flex-grow border-t border-slate-200" />
                  <span className="mx-2 shrink-0 text-[10px] font-semibold uppercase text-slate-400">
                    ou
                  </span>
                  <div className="flex-grow border-t border-slate-200" />
                </div>

                <button
                  type="button"
                  disabled={cardLoading || unlocking}
                  onClick={() => void onCreateCardCheckout()}
                  className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-800 transition hover:bg-slate-100 disabled:opacity-60"
                >
                  <CreditCard className="h-4 w-4 text-indigo-700" />
                  {cardLoading
                    ? "Redirecionando ao Mercado Pago..."
                    : "Pagar com Cartão de Crédito (até 12x)"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
