"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  CheckCircle2,
  FileSearch,
  Loader2,
  Lock,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { getStoredAuthSession, openAuthModal, runSampleAudit } from "@/lib/api";
import { formatCentsToBrl, formatNcm } from "@/lib/formatters";

type SimulationPhase = "idle" | "running" | "completed";
type FindingFilter = "ALL" | "MEDICAMENTOS" | "COSMETICOS";

interface DemoFindingRow {
  ncmCode: string;
  description: string;
  sectorKey: "MEDICAMENTOS" | "COSMETICOS";
  sectorLabel: string;
  legalBasis: string;
  itemsCount: number;
  auditedRevenueCents: number;
  pisCofinsCents: number;
  icmsStCents: number;
  totalCreditCents: number;
  cfopSample: string;
  csosnSample: string;
}

const SIMULATION_STEPS = [
  "Lendo 142 XMLs (NF-e 55 / NFC-e 65) e validando chaves Módulo-11...",
  "Expurgando 4 notas canceladas (Evento 110111) e CFOPs não comerciais...",
  "Cruzando 1.180 itens com a Matriz Legal (Lei 10.147/2000 e ICMS-ST)...",
  "Apurando crédito centavo a centavo no Anexo I + atualização SELIC...",
] as const;

const DEMO_SUMMARY = {
  companyName: "Farmácia Modelo Ltda",
  cnpjFormatted: "00.000.000/0001-91",
  totalXmls: 142,
  authorizedInvoices: 138,
  cancelledIgnored: 4,
  totalItems: 1180,
  rbt12Cents: 144_000_000,
  effectiveRateStr: "9,1375%",
  totalRecoverableCents: 3_842_050,
  principalCents: 3_118_000,
  selicCents: 724_050,
  pisCofinsTotalCents: 2_284_000,
  icmsStTotalCents: 834_000,
} as const;

const DEMO_FINDINGS: DemoFindingRow[] = [
  {
    ncmCode: "30049099",
    description: "DIPIRONA SÓDICA 500MG / MEDICAMENTOS GENÉRICOS",
    sectorKey: "MEDICAMENTOS",
    sectorLabel: "Farmácia e Medicamentos",
    legalBasis: 'Lei nº 10.147/2000, art. 1º, I, "a"',
    itemsCount: 412,
    auditedRevenueCents: 19_840_000,
    pisCofinsCents: 281_530,
    icmsStCents: 601_150,
    totalCreditCents: 882_680,
    cfopSample: "5405",
    csosnSample: "500",
  },
  {
    ncmCode: "33049990",
    description: "PROTETOR SOLAR FACIAL FPS 60 DERMOCOSMÉTICO",
    sectorKey: "COSMETICOS",
    sectorLabel: "Perfumaria e Higiene Pessoal",
    legalBasis: 'Lei nº 10.147/2000, art. 1º, I, "b"',
    itemsCount: 186,
    auditedRevenueCents: 9_420_000,
    pisCofinsCents: 133_670,
    icmsStCents: 285_425,
    totalCreditCents: 419_095,
    cfopSample: "5405",
    csosnSample: "500",
  },
  {
    ncmCode: "33051000",
    description: "SHAMPOO ANTICASPA TERAPÊUTICO 200ML",
    sectorKey: "COSMETICOS",
    sectorLabel: "Perfumaria e Higiene Pessoal",
    legalBasis: 'Lei nº 10.147/2000, art. 1º, I, "b"',
    itemsCount: 145,
    auditedRevenueCents: 6_250_000,
    pisCofinsCents: 88_688,
    icmsStCents: 189_375,
    totalCreditCents: 278_063,
    cfopSample: "5405",
    csosnSample: "500",
  },
];

const DEMO_LOCKED_ROWS = [
  {
    sectorHint: "Medicamentos Lista Positiva / Neutra",
    itemsCount: 194,
  },
  {
    sectorHint: "Higiene Pessoal e Fraldas / Dentifrícios",
    itemsCount: 129,
  },
  {
    sectorHint: "Demais 9 grupos NCM e 12 competências PGDAS-D",
    itemsCount: 114,
  },
] as const;

export function InteractiveDemoPreview() {
  const router = useRouter();
  const [phase, setPhase] = useState<SimulationPhase>("idle");
  const [progress, setProgress] = useState(0);
  const [filter, setFilter] = useState<FindingFilter>("ALL");
  const [selectedNcm, setSelectedNcm] = useState<string>(DEMO_FINDINGS[0].ncmCode);
  const [launchingRealDemo, setLaunchingRealDemo] = useState(false);

  useEffect(() => {
    if (phase !== "running") return;

    const startedAt = Date.now();
    const durationMs = 1350;

    const timer = window.setInterval(() => {
      const elapsed = Date.now() - startedAt;
      const pct = Math.min(100, Math.round((elapsed / durationMs) * 100));
      setProgress(pct);
      if (pct >= 100) {
        window.clearInterval(timer);
        setPhase("completed");
      }
    }, 45);

    return () => window.clearInterval(timer);
  }, [phase]);

  const activeStepIndex = useMemo(() => {
    if (progress < 25) return 0;
    if (progress < 55) return 1;
    if (progress < 85) return 2;
    return 3;
  }, [progress]);

  const visibleFindings = useMemo(() => {
    if (filter === "ALL") return DEMO_FINDINGS;
    return DEMO_FINDINGS.filter((item) => item.sectorKey === filter);
  }, [filter]);

  const inspectedFinding = useMemo(() => {
    return (
      visibleFindings.find((item) => item.ncmCode === selectedNcm) ??
      visibleFindings[0] ??
      DEMO_FINDINGS[0]
    );
  }, [visibleFindings, selectedNcm]);

  const handleStartSimulation = () => {
    setProgress(4);
    setFilter("ALL");
    setSelectedNcm(DEMO_FINDINGS[0].ncmCode);
    setPhase("running");
  };

  const handleRealAuditCta = () => {
    const session = getStoredAuthSession();
    if (!session) {
      openAuthModal("register");
      return;
    }
    const formEl = document.getElementById("real-audit-form");
    if (formEl) {
      formEl.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  const handleOpenRealDossierDemo = async () => {
    try {
      setLaunchingRealDemo(true);
      const res = await runSampleAudit("drogaria");
      router.push(`/audits/${res.public_token}`);
    } finally {
      setLaunchingRealDemo(false);
    }
  };

  return (
    <section
      aria-labelledby="interactive-demo-title"
      className="overflow-hidden rounded-md border border-zinc-200 bg-white shadow-2xs"
    >
      {/* Barra superior da simulação */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-steel/35 bg-obsidian px-6 py-5 text-ice">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-sm border border-emerald-500/35 bg-emerald-950/40 px-2.5 py-0.5 font-mono text-[11px] font-bold text-emerald-300">
              <Sparkles className="h-3.5 w-3.5" />
              Teste o Mecanismo Agora (Lote de Exemplo)
            </span>
            <span className="rounded-sm border border-steel/35 bg-graphite px-2.5 py-0.5 font-mono text-[11px] text-silver">
              Simulação 100% Client-Side • Dados Fictícios
            </span>
          </div>
          <h2 id="interactive-demo-title" className="font-display text-lg font-bold tracking-tight sm:text-xl">
            {DEMO_SUMMARY.companyName} — <span className="font-mono">CNPJ {DEMO_SUMMARY.cnpjFormatted}</span>
          </h2>
          <p className="text-xs text-silver/80">
            {DEMO_SUMMARY.totalXmls} notas fiscais simuladas (NF-e 55 e NFC-e 65) • RBT12{" "}
            <span className="font-mono font-semibold text-ice">
              {formatCentsToBrl(DEMO_SUMMARY.rbt12Cents)}
            </span>{" "}
            (4ª Faixa Anexo I • Alíquota Efetiva{" "}
            <span className="font-mono font-semibold text-emerald-300">
              {DEMO_SUMMARY.effectiveRateStr}
            </span>
            )
          </p>
        </div>

        {phase === "completed" ? (
          <button
            type="button"
            onClick={handleStartSimulation}
            className="inline-flex items-center gap-2 rounded-md border border-steel/45 bg-graphite px-4 py-2.5 text-xs font-bold text-ice transition hover:border-titanium hover:bg-elevated"
          >
            <RotateCcw className="h-4 w-4 text-emerald-300" />
            Reiniciar Simulação
          </button>
        ) : (
          <button
            type="button"
            disabled={phase === "running"}
            onClick={handleStartSimulation}
            className="inline-flex items-center gap-2 rounded-md bg-emerald-600 px-5 py-2.5 text-sm font-bold text-white shadow-2xs transition hover:bg-emerald-700 disabled:cursor-wait disabled:opacity-75"
          >
            <Play className="h-4 w-4 fill-current" />
            {phase === "running" ? "Auditando Lote..." : "Simular Auditoria"}
          </button>
        )}
      </div>

      {/* Estado 1: Idle */}
      {phase === "idle" && (
        <div className="grid gap-6 p-6 lg:grid-cols-[1.4fr_0.6fr] lg:items-center">
          <div className="space-y-3">
            <h3 className="font-display text-base font-bold text-slate-900">
              Veja o motor fiscal operando antes mesmo de criar sua conta
            </h3>
            <p className="text-xs leading-relaxed text-slate-600 sm:text-sm">
              Clique em <strong>Simular Auditoria</strong> para acompanhar a leitura do lote fictício
              da <strong>{DEMO_SUMMARY.companyName}</strong> ({DEMO_SUMMARY.totalXmls} notas fiscais
              simuladas, {DEMO_SUMMARY.totalItems} itens vendidos e {DEMO_SUMMARY.cancelledIgnored}{" "}
              eventos de cancelamento 110111) e conferir a apuração de PIS/COFINS Monofásico e ICMS-ST.
            </p>
            <div className="flex flex-wrap gap-2 pt-1 font-mono text-[11px] font-medium text-slate-700">
              <span className="rounded-sm border border-zinc-200 bg-zinc-100 px-2.5 py-1">
                142 XMLs simulados
              </span>
              <span className="rounded-sm border border-zinc-200 bg-zinc-100 px-2.5 py-1">
                Expurgo de Evento 110111
              </span>
              <span className="rounded-sm border border-zinc-200 bg-zinc-100 px-2.5 py-1">
                Lei 10.147/2000 + LC 123/2006
              </span>
            </div>
          </div>

          <div className="flex flex-col items-stretch justify-center rounded-md border border-emerald-300/80 bg-emerald-50/60 p-4 text-center">
            <p className="text-xs font-semibold text-emerald-900">
              Lote Fictício Pronto para Demonstração
            </p>
            <p className="mt-1 text-[11px] text-emerald-800/80">
              Nenhum dado real é enviado nesta prévia.
            </p>
            <button
              type="button"
              onClick={handleStartSimulation}
              className="mt-3 inline-flex items-center justify-center gap-2 rounded-md bg-emerald-700 px-4 py-2.5 text-sm font-bold text-white shadow-2xs transition hover:bg-emerald-800"
            >
              <Play className="h-4 w-4 fill-current" />
              Simular Auditoria
            </button>
          </div>
        </div>
      )}

      {/* Estado 2: Running (progresso em tempo real) */}
      {phase === "running" && (
        <div className="space-y-4 p-6">
          <div className="flex items-center justify-between text-xs font-bold text-slate-800">
            <span className="inline-flex items-center gap-2">
              <FileSearch className="h-4 w-4 animate-pulse text-slate-700" />
              {SIMULATION_STEPS[activeStepIndex]}
            </span>
            <span className="font-mono tabular-nums text-emerald-800">{progress}%</span>
          </div>

          <div className="h-2.5 w-full overflow-hidden rounded-sm bg-zinc-200">
            <div
              className="h-full rounded-sm bg-obsidian transition-all duration-75"
              style={{ width: `${progress}%` }}
            />
          </div>

          <div className="grid gap-2 sm:grid-cols-4">
            {SIMULATION_STEPS.map((label, idx) => {
              const done = idx < activeStepIndex;
              const current = idx === activeStepIndex;
              return (
                <div
                  key={label}
                  className={`rounded-md border px-3 py-2 font-mono text-[11px] transition ${
                    done
                      ? "border-emerald-300/80 bg-emerald-50/75 font-semibold text-emerald-800"
                      : current
                      ? "border-zinc-400 bg-zinc-100 font-semibold text-slate-900"
                      : "border-zinc-200 bg-slate-50 text-slate-400"
                  }`}
                >
                  Etapa {idx + 1}/4 {done ? "• Concluída" : current ? "• Em execução" : ""}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Estado 3: Completed */}
      {phase === "completed" && (
        <div className="space-y-6 p-6">
          {/* Card com valor total recuperável fictício */}
          <div className="grid gap-4 rounded-md border border-steel/40 bg-obsidian p-5 text-ice lg:grid-cols-[1.2fr_1.8fr] lg:items-center">
            <div>
              <p className="font-mono text-[11px] font-bold uppercase tracking-wider text-emerald-400">
                Valor Recuperável Estimado (Simulação Fictícia)
              </p>
              <p className="mt-1 font-mono text-3xl font-extrabold tabular-nums text-emerald-400 sm:text-4xl">
                {formatCentsToBrl(DEMO_SUMMARY.totalRecoverableCents)}
              </p>
              <p className="mt-1.5 text-xs text-silver/80 tabular-nums">
                Principal:{" "}
                <strong className="font-mono text-ice">
                  {formatCentsToBrl(DEMO_SUMMARY.principalCents)}
                </strong>{" "}
                + SELIC:{" "}
                <strong className="font-mono text-ice">
                  {formatCentsToBrl(DEMO_SUMMARY.selicCents)}
                </strong>
              </p>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-md border border-steel/30 bg-graphite p-3">
                <p className="font-mono text-[10px] font-semibold uppercase text-titanium">
                  PIS/COFINS Monofásico
                </p>
                <p className="mt-1 font-mono text-base font-bold tabular-nums text-ice">
                  {formatCentsToBrl(DEMO_SUMMARY.pisCofinsTotalCents)}
                </p>
                <p className="text-[10px] text-silver/70">Lei 10.147/2000</p>
              </div>

              <div className="rounded-md border border-steel/30 bg-graphite p-3">
                <p className="font-mono text-[10px] font-semibold uppercase text-titanium">
                  ICMS-ST (CFOP 5405)
                </p>
                <p className="mt-1 font-mono text-base font-bold tabular-nums text-ice">
                  {formatCentsToBrl(DEMO_SUMMARY.icmsStTotalCents)}
                </p>
                <p className="text-[10px] text-silver/70">CSOSN 500 • LC 123</p>
              </div>

              <div className="rounded-md border border-amber-500/35 bg-amber-950/35 p-3">
                <p className="font-mono text-[10px] font-semibold uppercase text-amber-200">
                  Notas Auditadas
                </p>
                <p className="mt-1 font-mono text-base font-bold tabular-nums text-amber-300">
                  {DEMO_SUMMARY.authorizedInvoices} válidas
                </p>
                <p className="text-[10px] text-amber-100/80">
                  {DEMO_SUMMARY.cancelledIgnored} canceladas (110111) expurgadas
                </p>
              </div>
            </div>
          </div>

          {/* Controles interativos da tabela de exemplo */}
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-emerald-700" />
                <h3 className="font-display text-sm font-bold text-slate-900">
                  Amostra Interativa de NCMs Monofásicos (Clique em uma linha para inspecionar)
                </h3>
              </div>

              <div className="flex flex-wrap gap-1.5 text-xs font-semibold">
                {(
                  [
                    { key: "ALL", label: "Todos da Amostra (3)" },
                    { key: "MEDICAMENTOS", label: "Medicamentos (Cap. 30)" },
                    { key: "COSMETICOS", label: "Cosméticos & Higiene (Cap. 33)" },
                  ] as const
                ).map((opt) => (
                  <button
                    key={opt.key}
                    type="button"
                    onClick={() => setFilter(opt.key)}
                    className={`rounded-md border px-3 py-1.5 transition ${
                      filter === opt.key
                        ? "border-obsidian bg-obsidian text-ice"
                        : "border-zinc-300 bg-zinc-100 text-slate-700 hover:bg-zinc-200/70"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-hidden rounded-md border border-zinc-200">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-zinc-200 text-sm">
                  <thead className="bg-zinc-100/90 text-left font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                    <tr>
                      <th className="px-4 py-3">NCM</th>
                      <th className="px-4 py-3">Produto / Amostra</th>
                      <th className="px-4 py-3">Enquadramento Legal</th>
                      <th className="px-4 py-3 text-right">Vendas</th>
                      <th className="px-4 py-3 text-right">PIS / COFINS</th>
                      <th className="px-4 py-3 text-right">ICMS-ST</th>
                      <th className="px-4 py-3 text-right">Crédito</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-100 bg-white">
                    {visibleFindings.map((item) => {
                      const isSelected = inspectedFinding.ncmCode === item.ncmCode;
                      return (
                        <tr
                          key={item.ncmCode}
                          onClick={() => setSelectedNcm(item.ncmCode)}
                          className={`cursor-pointer transition ${
                            isSelected ? "bg-emerald-50/70" : "hover:bg-slate-50"
                          }`}
                        >
                          <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-bold text-slate-900 tabular-nums">
                            {formatNcm(item.ncmCode)}
                          </td>
                          <td className="px-4 py-3">
                            <div className="font-semibold text-slate-900">{item.description}</div>
                            <div className="text-xs text-slate-500">
                              {item.sectorLabel} • {item.itemsCount} itens simulados
                            </div>
                          </td>
                          <td className="px-4 py-3 text-xs">
                            <span className="inline-flex items-center gap-1 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2 py-0.5 font-mono text-[11px] font-medium text-emerald-800">
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              {item.legalBasis}
                            </span>
                          </td>
                          <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                            {formatCentsToBrl(item.auditedRevenueCents)}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                            {formatCentsToBrl(item.pisCofinsCents)}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums text-slate-700">
                            {formatCentsToBrl(item.icmsStCents)}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold tabular-nums text-emerald-800">
                            {formatCentsToBrl(item.totalCreditCents)}
                          </td>
                        </tr>
                      );
                    })}

                    {/* Prévia borrada/travada do dossiê completo */}
                    {DEMO_LOCKED_ROWS.map((locked, idx) => (
                      <tr
                        key={`demo-locked-${idx}`}
                        className="select-none bg-slate-50/90 text-slate-400"
                      >
                        <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-semibold blur-[2px]">
                          ****.**.**
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-500">
                            <Lock className="h-3.5 w-3.5 text-amber-700" />
                            <span>
                              [DOSSIÊ COMPLETO BLOQUEADO NA SIMULAÇÃO — 14 GRUPOS NCM E 12
                              COMPETÊNCIAS PGDAS-D]
                            </span>
                          </div>
                          <div className="text-[11px] text-slate-400">
                            {locked.sectorHint} • {locked.itemsCount} itens ocultos
                          </div>
                        </td>
                        <td className="px-4 py-3 text-xs blur-[3px]">Lei Federal Monofásica</td>
                        <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums blur-[4px]">
                          R$ **.***,**
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums blur-[4px]">
                          R$ *.***,**
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-right font-mono tabular-nums blur-[4px]">
                          R$ *.***,**
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold tabular-nums blur-[4px]">
                          R$ *.***,**
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Memória do item selecionado */}
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-zinc-200 bg-zinc-100/70 px-4 py-2.5 text-xs text-slate-700">
              <span>
                <strong>Detalhe do NCM {formatNcm(inspectedFinding.ncmCode)}:</strong> CFOP{" "}
                <code className="font-mono font-semibold">{inspectedFinding.cfopSample}</code> •
                CSOSN <code className="font-mono font-semibold">{inspectedFinding.csosnSample}</code>{" "}
                • Enquadramento:{" "}
                <span className="font-semibold text-emerald-800">{inspectedFinding.legalBasis}</span>
              </span>
              <span className="font-mono font-bold text-emerald-800 tabular-nums">
                Crédito da linha: {formatCentsToBrl(inspectedFinding.totalCreditCents)}
              </span>
            </div>
          </div>

          {/* CTA de conversão */}
          <div className="flex flex-col items-start justify-between gap-4 rounded-md border border-emerald-300/80 bg-emerald-50/75 p-5 lg:flex-row lg:items-center">
            <div className="space-y-1">
              <p className="font-display text-sm font-bold text-slate-900">
                Pronto para descobrir o crédito real nos XMLs do seu cliente?
              </p>
              <p className="text-xs text-slate-600">
                Crie sua conta gratuita do escritório em segundos e audite lotes reais (.ZIP ou .XML)
                com exportação oficial PGDAS-D (.XLSX) e Parecer White-Label (.PDF).
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                disabled={launchingRealDemo}
                onClick={() => void handleOpenRealDossierDemo()}
                className="inline-flex shrink-0 items-center gap-2 rounded-md border border-zinc-300 bg-white px-4 py-3 text-xs font-bold text-slate-900 shadow-2xs transition hover:border-obsidian hover:bg-zinc-100 disabled:opacity-60"
              >
                {launchingRealDemo ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <FileSearch className="h-4 w-4 text-emerald-700" />
                )}
                {launchingRealDemo
                  ? "Gerando Dossiê..."
                  : "Abrir Relatório Real & Testar Checkout Pix/Cartão"}
              </button>

              <button
                type="button"
                onClick={handleRealAuditCta}
                className="inline-flex shrink-0 items-center gap-2 rounded-md bg-obsidian px-5 py-3 text-sm font-bold text-ice shadow-2xs transition hover:bg-graphite"
              >
                Subir Meus XMLs Reais Agora
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
