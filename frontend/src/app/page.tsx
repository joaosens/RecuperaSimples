"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  FileCheck2,
  Loader2,
  Lock,
  Play,
  ShieldAlert,
  TrendingUp,
  Unlock,
} from "lucide-react";
import { AccountingPortfolioPanel } from "@/components/AccountingPortfolioPanel";
import { EffectiveRateCard } from "@/components/EffectiveRateCard";
import { FiscalZipDropzone } from "@/components/FiscalZipDropzone";
import { InteractiveDemoPreview } from "@/components/InteractiveDemoPreview";
import {
  AUTH_EVENT_NAME,
  AuditListResponse,
  TenantPortfolioResponse,
  fetchTenantPortfolio,
  getStoredAuthSession,
  listAudits,
  runSampleAudit,
  uploadAuditBatch,
} from "@/lib/api";
import {
  calculateAnexo1Preview,
  formatCentsToBrl,
  formatCnpj,
  parseBrlInputToCents,
} from "@/lib/formatters";

const RBT12_PRESETS = [
  { label: "R$ 150 mil", cents: 15_000_000 },
  { label: "R$ 600 mil", cents: 60_000_000 },
  { label: "R$ 1,2 milhão", cents: 120_000_000 },
  { label: "R$ 2,4 milhões", cents: 240_000_000 },
  { label: "R$ 4,0 milhões (6ª Faixa)", cents: 400_000_000 },
];

export default function HomePage() {
  const router = useRouter();

  const [companyName, setCompanyName] = useState("");
  const [cnpj, setCnpj] = useState("");
  const [rbt12Input, setRbt12Input] = useState("");
  const [alreadySegPisCofins, setAlreadySegPisCofins] = useState(false);
  const [alreadySegIcmsSt, setAlreadySegIcmsSt] = useState(false);
  const [files, setFiles] = useState<File[]>([]);

  const [submitting, setSubmitting] = useState(false);
  const [runningSample, setRunningSample] = useState<
    "drogaria" | "autopecas" | "bebidas" | null
  >(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [portfolio, setPortfolio] = useState<AuditListResponse | null>(null);
  const [tenantPortfolio, setTenantPortfolio] = useState<TenantPortfolioResponse | null>(null);
  const [portfolioError, setPortfolioError] = useState<string | null>(null);
  const [loadingPortfolio, setLoadingPortfolio] = useState(true);

  const parsedRbt12Cents = useMemo(
    () => parseBrlInputToCents(rbt12Input),
    [rbt12Input]
  );

  const rbt12Cents = useMemo(() => {
    if (parsedRbt12Cents <= 0) return 0;
    return Math.min(480_000_000, parsedRbt12Cents);
  }, [parsedRbt12Cents]);

  const ratePreview = useMemo(() => {
    if (rbt12Cents <= 0) {
      return {
        rbt12Cents: 0,
        bracket: 1,
        nominalRateBps: 400,
        deductionCents: 0,
        effectiveRateBps: 400,
        effectiveRatePercent: "4,0000%",
        pisShareBps: 276,
        cofinsShareBps: 1274,
        icmsShareBps: 3400,
        sublimiteIcmsOutsideDas: false,
      };
    }
    return calculateAnexo1Preview(rbt12Cents);
  }, [rbt12Cents]);

  useEffect(() => {
    let active = true;
    const loadData = async () => {
      setLoadingPortfolio(true);
      setPortfolioError(null);
      try {
        const listRes = await listAudits();
        if (active) setPortfolio(listRes);
        const session = getStoredAuthSession();
        if (session) {
          const tp = await fetchTenantPortfolio();
          if (active) setTenantPortfolio(tp);
        } else if (active) {
          setTenantPortfolio(null);
        }
      } catch (err) {
        if (active) {
          setPortfolioError(
            err instanceof Error ? err.message : "Erro ao carregar carteira de auditorias."
          );
        }
      } finally {
        if (active) setLoadingPortfolio(false);
      }
    };

    void loadData();
    const handler = () => void loadData();
    window.addEventListener(AUTH_EVENT_NAME, handler);
    return () => {
      active = false;
      window.removeEventListener(AUTH_EVENT_NAME, handler);
    };
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    if (parsedRbt12Cents <= 0) {
      setErrorMsg("Informe a Receita Bruta Acumulada em 12 Meses (RBT12) válida.");
      return;
    }
    if (files.length === 0) {
      setErrorMsg("Selecione um arquivo .ZIP ou múltiplos .XMLs para iniciar a auditoria.");
      return;
    }

    try {
      setSubmitting(true);
      const res = await uploadAuditBatch({
        files,
        companyName,
        cnpj,
        rbt12Cents,
        alreadySegregatedPisCofins: alreadySegPisCofins,
        alreadySegregatedIcmsSt: alreadySegIcmsSt,
      });
      router.push(`/audits/${res.public_token}`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao processar lote XML.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRunSample = async (
    slug: "drogaria" | "autopecas" | "bebidas"
  ) => {
    setErrorMsg(null);
    try {
      setRunningSample(slug);
      const res = await runSampleAudit(slug, {
        rbt12Cents: rbt12Cents > 0 ? rbt12Cents : undefined,
        alreadySegregatedPisCofins: alreadySegPisCofins,
        alreadySegregatedIcmsSt: alreadySegIcmsSt,
      });
      router.push(`/audits/${res.public_token}`);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Erro ao executar lote de demonstração."
      );
    } finally {
      setRunningSample(null);
    }
  };

  return (
    <div className="space-y-10">
      {/* Hero + Diagnóstico Instantâneo */}
      <section className="grid gap-8 lg:grid-cols-[1.15fr_0.85fr] lg:items-start">
        <div className="space-y-6">
          <div className="space-y-3">
            <span className="inline-flex items-center gap-1.5 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-3 py-1 font-mono text-[11px] font-bold uppercase tracking-wider text-emerald-800">
              <TrendingUp className="h-3.5 w-3.5" />
              Simples Nacional • Anexo I Comércio • Últimos 60 meses
            </span>
            <h1 className="font-display text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Descubra em segundos quanto DAS foi pago a maior nos XMLs do seu cliente
            </h1>
            <p className="text-sm leading-relaxed text-slate-600 sm:text-base">
              Auditoria determinística item a item de <strong>NF-e (55)</strong> e{" "}
              <strong>NFC-e (65)</strong> para recuperar{" "}
              <span className="font-semibold text-emerald-800">PIS/COFINS Monofásico</span> e{" "}
              <span className="font-semibold text-slate-900">ICMS-ST</span> com expurgo automático de notas canceladas (110111).
            </p>
          </div>

          <form
            id="real-audit-form"
            onSubmit={handleSubmit}
            className="space-y-5 rounded-md border border-zinc-200 bg-white p-6 shadow-2xs"
          >
            <div className="flex items-center justify-between border-b border-zinc-200 pb-3">
              <h2 className="font-display text-base font-bold text-slate-900">
                Diagnóstico Gratuito em 10 Segundos
              </h2>
              <span className="font-mono text-[11px] font-medium text-slate-500">
                Processamento em memória • Zero LLM
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  Razão Social da Empresa
                </label>
                <input
                  type="text"
                  required
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="Ex: Razão Social da Empresa Ltda"
                  className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 text-sm text-slate-900 focus:border-obsidian focus:outline-none"
                />
              </div>

              <div>
                <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  CNPJ (14 dígitos)
                </label>
                <input
                  type="text"
                  required
                  value={cnpj}
                  onChange={(e) => setCnpj(e.target.value)}
                  placeholder="00.000.000/0001-00"
                  className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-obsidian focus:outline-none"
                />
              </div>
            </div>

            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  Receita Bruta Acumulada em 12 Meses — RBT12 (R$)
                </label>
                <span className="font-mono text-xs font-semibold text-slate-800 tabular-nums">
                  {parsedRbt12Cents > 0
                    ? `Enquadrado na ${ratePreview.bracket}ª Faixa (${ratePreview.effectiveRatePercent})`
                    : "Informe o RBT12 para enquadrar a faixa"}
                </span>
              </div>
              <input
                type="text"
                required
                value={rbt12Input}
                onChange={(e) => setRbt12Input(e.target.value)}
                placeholder="Ex: 1.200.000,00"
                className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm font-semibold text-slate-900 tabular-nums focus:border-obsidian focus:outline-none"
              />
              <div className="mt-2 flex flex-wrap gap-1.5">
                {RBT12_PRESETS.map((preset) => (
                  <button
                    key={preset.cents}
                    type="button"
                    onClick={() =>
                      setRbt12Input(
                        formatCentsToBrl(preset.cents).replace("R$ ", "")
                      )
                    }
                    className="rounded-sm border border-zinc-300 bg-zinc-100 px-2 py-1 font-mono text-[11px] font-medium text-slate-700 hover:border-obsidian hover:bg-zinc-200"
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid gap-2.5 rounded-md border border-zinc-200 bg-zinc-100/70 p-3 sm:grid-cols-2">
              <label className="flex cursor-pointer items-start gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={alreadySegPisCofins}
                  onChange={(e) => setAlreadySegPisCofins(e.target.checked)}
                  className="mt-0.5 rounded-sm border-zinc-300 text-obsidian focus:ring-obsidian"
                />
                <span>A empresa <strong>já segregava</strong> PIS/COFINS Monofásico no PGDAS-D</span>
              </label>

              <label className="flex cursor-pointer items-start gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={alreadySegIcmsSt}
                  onChange={(e) => setAlreadySegIcmsSt(e.target.checked)}
                  className="mt-0.5 rounded-sm border-zinc-300 text-obsidian focus:ring-obsidian"
                />
                <span>A empresa <strong>já segregava</strong> ICMS-ST no PGDAS-D</span>
              </label>
            </div>

            <FiscalZipDropzone
              files={files}
              onFilesChange={setFiles}
              disabled={submitting}
            />

            {errorMsg && (
              <div className="flex items-start gap-2 rounded-md border border-rose-300/80 bg-rose-50/75 p-3 text-xs text-rose-800">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
                <span>{errorMsg}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || runningSample !== null}
              className="flex w-full items-center justify-center gap-2 rounded-md bg-emerald-700 px-5 py-3 text-sm font-bold text-white shadow-2xs transition hover:bg-emerald-800 disabled:opacity-60"
            >
              {submitting ? (
                "Auditando XMLs e calculando crédito..."
              ) : (
                <>
                  Auditar Lote XML e Calcular Crédito Gratuitamente
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>

            <div className="space-y-2 rounded-md border border-zinc-200 bg-zinc-100/80 p-3.5">
              <p className="font-mono text-[11px] font-semibold text-slate-700">
                Sem lote .ZIP no computador agora? Execute uma auditoria real com XMLs SEFAZ de demonstração:
              </p>
              <div className="grid gap-2 sm:grid-cols-3">
                {(
                  [
                    {
                      slug: "drogaria",
                      label: "Testar Agora: Drogaria",
                      meta: "35 NFC-es • 2 Canceladas",
                    },
                    {
                      slug: "autopecas",
                      label: "Testar Agora: Autopeças",
                      meta: "25 XMLs • Mono + ST",
                    },
                    {
                      slug: "bebidas",
                      label: "Testar Agora: Bebidas",
                      meta: "30 NFC-es • Lei 13.097",
                    },
                  ] as const
                ).map((sample) => {
                  const isRunning = runningSample === sample.slug;
                  return (
                    <button
                      key={sample.slug}
                      type="button"
                      disabled={submitting || runningSample !== null}
                      onClick={() => void handleRunSample(sample.slug)}
                      className="flex items-start gap-2 rounded-sm border border-zinc-300 bg-white px-3 py-2 text-left transition hover:border-obsidian hover:bg-zinc-50 disabled:opacity-60"
                    >
                      {isRunning ? (
                        <Loader2 className="mt-0.5 h-3.5 w-3.5 shrink-0 animate-spin text-emerald-700" />
                      ) : (
                        <Play className="mt-0.5 h-3.5 w-3.5 shrink-0 fill-current text-emerald-700" />
                      )}
                      <div>
                        <span className="block text-xs font-semibold text-slate-800">
                          {isRunning ? "Processando..." : sample.label}
                        </span>
                        <span className="block font-mono text-[10px] text-slate-500">
                          {sample.meta}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          </form>
        </div>

        {/* Coluna Direita: Simulador ao vivo da Faixa + Garantias Técnicas */}
        <div className="space-y-4">
          <EffectiveRateCard
            rbt12Cents={ratePreview.rbt12Cents}
            bracket={ratePreview.bracket}
            nominalRateBps={ratePreview.nominalRateBps}
            effectiveRateStr={ratePreview.effectiveRatePercent}
            effectiveRateBps={ratePreview.effectiveRateBps}
            pisShareBps={ratePreview.pisShareBps}
            cofinsShareBps={ratePreview.cofinsShareBps}
            icmsShareBps={ratePreview.icmsShareBps}
            sublimiteIcmsOutsideDas={ratePreview.sublimiteIcmsOutsideDas}
            compact
          />

          <div className="rounded-md border border-zinc-200 bg-white p-5 shadow-2xs">
            <h3 className="font-display text-sm font-bold text-slate-900">
              Por que contadores confiam no RecuperaSimples XML?
            </h3>
            <ul className="mt-3 space-y-2.5 text-xs text-slate-600">
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong>Expurgo Forense de Canceladas:</strong> Cruza eventos{" "}
                  <code className="font-mono text-slate-800">110111</code> e valida Módulo-11 das chaves de 44 dígitos.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong>Filtro Estrito Comercial:</strong> Descarta transferências (5152), devoluções (5202) e brindes (5910) para não inflar crédito.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong>Fechamento PGDAS-D 100%:</strong> Os 4 baldes exportados no Excel fecham centavo a centavo com o faturamento mensal.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong>Base Legal Auditável:</strong> Leis 10.147/2000, 10.485/2002, 13.097/2015, 9.718/1998 e LC 123/2006.
                </span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <InteractiveDemoPreview />

      {tenantPortfolio && <AccountingPortfolioPanel portfolio={tenantPortfolio} />}

      {/* Abaixo da dobra: Carteira de Empresas Auditadas do Escritório Contábil */}
      <section className="space-y-4">
        {portfolioError && (
          <div className="rounded-md border border-rose-300/80 bg-rose-50/75 px-4 py-3 text-xs text-rose-800">
            {portfolioError}
          </div>
        )}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-xl font-bold text-slate-900">
              Carteira de Auditorias do Escritório
            </h2>
            <p className="text-xs text-slate-500">
              Acompanhe diagnósticos gratuitos e dossiês PGDAS-D já liberados para retificação.
            </p>
          </div>

          {portfolio && (
            <div className="flex flex-wrap gap-3">
              <div className="rounded-md border border-zinc-200 bg-white px-3.5 py-2 shadow-2xs">
                <p className="font-mono text-[10px] font-medium uppercase text-slate-500">Faturamento Auditado</p>
                <p className="font-mono text-sm font-bold tabular-nums text-slate-900">
                  {formatCentsToBrl(portfolio.kpis.total_audited_revenue_cents)}
                </p>
              </div>
              <div className="rounded-md border border-emerald-300/80 bg-emerald-50/75 px-3.5 py-2 shadow-2xs">
                <p className="font-mono text-[10px] font-medium uppercase text-emerald-800">Créditos Identificados</p>
                <p className="font-mono text-sm font-bold tabular-nums text-emerald-800">
                  {formatCentsToBrl(portfolio.kpis.total_credits_identified_cents)}
                </p>
              </div>
              <div className="rounded-md border border-zinc-200 bg-white px-3.5 py-2 shadow-2xs">
                <p className="font-mono text-[10px] font-medium uppercase text-slate-500">Dossiês Liberados</p>
                <p className="font-mono text-sm font-bold tabular-nums text-slate-900">
                  {portfolio.kpis.unlocked_audits} / {portfolio.kpis.total_audits}
                </p>
              </div>
            </div>
          )}
        </div>

        <div className="overflow-hidden rounded-md border border-zinc-200 bg-white shadow-2xs">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-zinc-200 text-sm">
              <thead className="bg-zinc-100/90 text-left font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                <tr>
                  <th className="px-4 py-3">Empresa / CNPJ</th>
                  <th className="px-4 py-3">Anexo I</th>
                  <th className="px-4 py-3 text-right">Notas Válidas</th>
                  <th className="px-4 py-3 text-right">Receita Auditada</th>
                  <th className="px-4 py-3 text-right">Crédito a Recuperar</th>
                  <th className="px-4 py-3 text-center">Status</th>
                  <th className="px-4 py-3 text-right">Ação</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {loadingPortfolio ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-500">
                      Carregando carteira de auditorias...
                    </td>
                  </tr>
                ) : !portfolio || portfolio.audits.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-500">
                      Nenhuma auditoria registrada ainda. Suba um lote XML acima.
                    </td>
                  </tr>
                ) : (
                  portfolio.audits.map((audit) => (
                    <tr key={audit.public_token} className="hover:bg-slate-50">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <Building2 className="h-4 w-4 shrink-0 text-slate-400" />
                          <div>
                            <div className="font-semibold text-slate-900">
                              {audit.company_name}
                            </div>
                            <div className="font-mono text-xs text-slate-500 tabular-nums">
                              {formatCnpj(audit.cnpj)}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-700">
                        <span className="font-semibold">{audit.anexo_bracket}ª Faixa</span>{" "}
                        <span className="font-mono text-slate-500 tabular-nums">
                          ({audit.effective_rate_str})
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-xs tabular-nums text-slate-700">
                        {audit.invoices_processed}
                        {audit.cancelled_ignored_count > 0 && (
                          <span className="block text-[10px] text-amber-700">
                            -{audit.cancelled_ignored_count} canceladas
                          </span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                        {formatCentsToBrl(audit.total_commercial_revenue_cents)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold tabular-nums text-emerald-700">
                        {formatCentsToBrl(audit.total_recoverable_cents)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-center">
                        {audit.is_unlocked ? (
                          <span className="inline-flex items-center gap-1 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-emerald-800">
                            <Unlock className="h-3 w-3" />
                            Dossiê Liberado
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-sm border border-amber-300/80 bg-amber-50/75 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-amber-800">
                            <Lock className="h-3 w-3" />
                            Diagnóstico Gratuito
                          </span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right">
                        <Link
                          href={`/audits/${audit.public_token}`}
                          className="inline-flex items-center gap-1 rounded-md bg-obsidian px-3 py-1.5 text-xs font-semibold text-ice transition hover:bg-graphite"
                        >
                          <FileCheck2 className="h-3.5 w-3.5" />
                          Abrir Relatório
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
