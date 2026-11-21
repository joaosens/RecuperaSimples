"use client";

import { Calculator, AlertTriangle } from "lucide-react";
import { formatBpsToPercent, formatCentsToBrl } from "@/lib/formatters";

interface EffectiveRateCardProps {
  rbt12Cents: number;
  bracket: number;
  nominalRateBps: number;
  effectiveRateStr: string;
  effectiveRateBps: number;
  pisShareBps: number;
  cofinsShareBps: number;
  icmsShareBps: number;
  sublimiteIcmsOutsideDas?: boolean;
  compact?: boolean;
}

export function EffectiveRateCard({
  rbt12Cents,
  bracket,
  nominalRateBps,
  effectiveRateStr,
  effectiveRateBps,
  pisShareBps,
  cofinsShareBps,
  icmsShareBps,
  sublimiteIcmsOutsideDas = bracket === 6,
  compact = false,
}: EffectiveRateCardProps) {
  return (
    <div className="rounded-md border border-zinc-200 bg-white p-4 shadow-2xs">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 pb-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md border border-zinc-300 bg-zinc-100 text-slate-800">
            <Calculator className="h-4 w-4" />
          </div>
          <div>
            <h3 className="font-display text-sm font-semibold text-slate-900">
              Enquadramento Anexo I — LC 123/2006
            </h3>
            <p className="text-xs text-slate-500">
              RBT12:{" "}
              <span className="font-mono font-medium tabular-nums text-slate-700">
                {formatCentsToBrl(rbt12Cents)}
              </span>
            </p>
          </div>
        </div>
        <span className="inline-flex items-center rounded-sm border border-zinc-300 bg-zinc-100 px-2.5 py-1 font-mono text-[11px] font-semibold text-slate-800">
          {bracket}ª Faixa do Comércio
        </span>
      </div>

      <div className={`mt-3 grid gap-3 ${compact ? "grid-cols-2" : "grid-cols-2 sm:grid-cols-5"}`}>
        <div className="rounded-md border border-zinc-200 bg-slate-50 p-2.5">
          <p className="font-mono text-[10px] font-medium uppercase tracking-wider text-slate-500">
            Alíquota Nominal
          </p>
          <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-800">
            {formatBpsToPercent(nominalRateBps)}
          </p>
        </div>

        <div className="rounded-md border border-emerald-300/80 bg-emerald-50/75 p-2.5">
          <p className="font-mono text-[10px] font-medium uppercase tracking-wider text-emerald-800">
            Alíquota Efetiva
          </p>
          <p className="mt-1 font-mono text-base font-bold tabular-nums text-emerald-800">
            {effectiveRateStr || formatBpsToPercent(effectiveRateBps)}
          </p>
        </div>

        <div className="rounded-md border border-zinc-200 bg-slate-50 p-2.5">
          <p className="font-mono text-[10px] font-medium uppercase tracking-wider text-slate-500">
            Repartição PIS
          </p>
          <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-800">
            {formatBpsToPercent(pisShareBps)}
          </p>
        </div>

        <div className="rounded-md border border-zinc-200 bg-slate-50 p-2.5">
          <p className="font-mono text-[10px] font-medium uppercase tracking-wider text-slate-500">
            Repartição COFINS
          </p>
          <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-800">
            {formatBpsToPercent(cofinsShareBps)}
          </p>
        </div>

        <div className="col-span-2 rounded-md border border-zinc-200 bg-slate-50 p-2.5 sm:col-span-1">
          <p className="font-mono text-[10px] font-medium uppercase tracking-wider text-slate-500">
            Repartição ICMS
          </p>
          <p className="mt-1 font-mono text-base font-semibold tabular-nums text-slate-800">
            {formatBpsToPercent(icmsShareBps)}
          </p>
        </div>
      </div>

      {sublimiteIcmsOutsideDas && (
        <div className="mt-3 flex items-start gap-2 rounded-md border border-amber-300/80 bg-amber-50/75 p-2.5 text-xs text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <span>
            <strong>6ª Faixa (Acima do Sublimite de R$ 3,6M):</strong> O ICMS é recolhido fora do DAS; portanto a repartição de ICMS-ST no PGDAS-D é zerada (0,00%) para evitar falso positivo.
          </span>
        </div>
      )}
    </div>
  );
}
