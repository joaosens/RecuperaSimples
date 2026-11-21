"use client";

import { Lock, Table2 } from "lucide-react";
import { CompetencySummary } from "@/lib/api";
import { formatBpsToPercent, formatCentsToBrl, formatCompetency } from "@/lib/formatters";

interface PgdasQuadrosPreviewProps {
  isUnlocked: boolean;
  competencies: CompetencySummary[];
  lockedCompetenciesCount: number;
}

export function PgdasQuadrosPreview({
  isUnlocked,
  competencies,
  lockedCompetenciesCount,
}: PgdasQuadrosPreviewProps) {
  if (!isUnlocked) {
    return (
      <div className="rounded-md border border-zinc-200 bg-white p-6 shadow-2xs">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md border border-zinc-300 bg-zinc-100 text-slate-700">
            <Lock className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-display text-base font-bold text-slate-900">
              Quadros de Segregação PGDAS-D por Competência
            </h3>
            <p className="mt-1 text-sm text-slate-600">
              Os valores exatos mês a mês das{" "}
              <span className="font-mono font-semibold tabular-nums">
                {lockedCompetenciesCount}
              </span>{" "}
              competências auditadas (nos 4 baldes oficiais da Receita Federal: Normal, Só Monofásico, Só ICMS-ST e Combinado) estão bloqueados no servidor e serão revelados imediatamente após o desbloqueio.
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-md border border-zinc-200 bg-white shadow-2xs">
      <div className="flex items-center justify-between border-b border-zinc-200 bg-zinc-100/70 px-5 py-4">
        <div className="flex items-center gap-2.5">
          <Table2 className="h-5 w-5 text-slate-700" />
          <div>
            <h3 className="font-display text-base font-bold text-slate-900">
              Quadro Oficial de Segregação para Retificação no PGDAS-D
            </h3>
            <p className="text-xs text-slate-500">
              Copie exatamente estes 4 baldes por competência na tela de retificação do Portal do Simples Nacional.
            </p>
          </div>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-zinc-200 text-xs">
          <thead className="bg-zinc-100/90 font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
            <tr>
              <th className="px-3 py-3 text-left">Comp.</th>
              <th className="px-3 py-3 text-right">1. Normal</th>
              <th className="px-3 py-3 text-right">2. Só Monofásico</th>
              <th className="px-3 py-3 text-right">3. Só ICMS-ST</th>
              <th className="px-3 py-3 text-right">4. Mono + ICMS-ST</th>
              <th className="px-3 py-3 text-right">Receita Total (100%)</th>
              <th className="px-3 py-3 text-right">Principal</th>
              <th className="px-3 py-3 text-right">SELIC</th>
              <th className="px-3 py-3 text-right">Total Atualizado</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {competencies.map((comp) => (
              <tr key={comp.competency} className="hover:bg-slate-50">
                <td className="whitespace-nowrap px-3 py-2.5 font-mono font-bold text-indigo-900">
                  {formatCompetency(comp.competency)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums text-slate-700">
                  {formatCentsToBrl(comp.revenue_normal_cents)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums text-slate-700">
                  {formatCentsToBrl(comp.revenue_mono_only_cents)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums text-slate-700">
                  {formatCentsToBrl(comp.revenue_st_only_cents)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums text-slate-700">
                  {formatCentsToBrl(comp.revenue_mono_and_st_cents)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono font-semibold tabular-nums text-slate-900">
                  {formatCentsToBrl(comp.total_commercial_revenue_cents)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums text-emerald-700">
                  {formatCentsToBrl(comp.principal_recoverable_cents)}
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums text-slate-600">
                  {formatCentsToBrl(comp.selic_interest_cents)} ({formatBpsToPercent(comp.selic_factor_bps)})
                </td>
                <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono font-bold tabular-nums text-emerald-700">
                  {formatCentsToBrl(comp.total_updated_cents)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
