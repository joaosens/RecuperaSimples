"use client";

import { useState } from "react";
import Link from "next/link";
import { Building2, CheckCircle2, FileCheck2, Lock, Search } from "lucide-react";
import type { TenantPortfolioResponse } from "@/lib/api";
import { formatCentsToBrl, formatCnpj, formatCompetency } from "@/lib/formatters";

interface AccountingPortfolioPanelProps {
  portfolio: TenantPortfolioResponse;
}

export function AccountingPortfolioPanel({ portfolio }: AccountingPortfolioPanelProps) {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<"ALL" | "PAID" | "LOCKED">("ALL");

  const filtered = portfolio.clients.filter((row) => {
    const matchesSearch =
      !search.trim() ||
      row.company_name.toLowerCase().includes(search.toLowerCase()) ||
      row.cnpj.includes(search.replace(/\D/g, ""));
    const matchesStatus =
      statusFilter === "ALL" ||
      (statusFilter === "PAID" && row.monthly_status === "PAID") ||
      (statusFilter === "LOCKED" && row.monthly_status !== "PAID");
    return matchesSearch && matchesStatus;
  });

  return (
    <section className="space-y-4 rounded-md border border-zinc-200 bg-white p-6 shadow-2xs">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-200 pb-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-sm border border-zinc-300 bg-zinc-100 px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase tracking-wider text-slate-700">
            <Building2 className="h-3.5 w-3.5" />
            Visão Geral da Carteira Contábil • {portfolio.tenant.firm_name}
          </span>
          <h2 className="mt-1.5 font-display text-xl font-bold text-slate-900">
            Consolidado de CNPJs da Contabilidade
          </h2>
          <p className="font-mono text-xs text-slate-500">
            {portfolio.tenant.firm_cnpj
              ? `CNPJ Escritório: ${formatCnpj(portfolio.tenant.firm_cnpj)} • `
              : ""}
            Isolamento Multi-Tenant Ativo
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <div className="rounded-md border border-zinc-200 bg-slate-50 px-3 py-2">
            <p className="font-mono text-[10px] font-semibold uppercase text-slate-500">CNPJs Únicos</p>
            <p className="font-mono text-base font-bold tabular-nums text-slate-900">
              {portfolio.kpis.total_cnpjs}
            </p>
          </div>
          <div className="rounded-md border border-emerald-300/80 bg-emerald-50/75 px-3 py-2">
            <p className="font-mono text-[10px] font-semibold uppercase text-emerald-800">R$ Recuperável</p>
            <p className="font-mono text-base font-bold tabular-nums text-emerald-800">
              {formatCentsToBrl(portfolio.kpis.total_recoverable_cents)}
            </p>
          </div>
          <div className="rounded-md border border-zinc-200 bg-slate-50 px-3 py-2">
            <p className="font-mono text-[10px] font-semibold uppercase text-slate-500">Dossiês PAID</p>
            <p className="font-mono text-base font-bold tabular-nums text-slate-900">
              {portfolio.kpis.paid_audits}
            </p>
          </div>
          <div className="rounded-md border border-amber-300/80 bg-amber-50/75 px-3 py-2">
            <p className="font-mono text-[10px] font-semibold uppercase text-amber-800">Pendentes</p>
            <p className="font-mono text-base font-bold tabular-nums text-amber-800">
              {portfolio.kpis.pending_audits}
            </p>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative min-w-[240px] max-w-sm flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filtrar por razão social ou CNPJ..."
            className="w-full rounded-md border border-zinc-300 py-1.5 pl-9 pr-3 text-xs text-slate-800 focus:border-obsidian focus:outline-none"
          />
        </div>
        <div className="flex gap-1.5 text-xs font-semibold">
          {(["ALL", "PAID", "LOCKED"] as const).map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`rounded-md border px-3 py-1.5 ${
                statusFilter === st
                  ? "border-obsidian bg-obsidian text-ice"
                  : "border-zinc-300 bg-zinc-100 text-slate-700 hover:bg-zinc-200/70"
              }`}
            >
              {st === "ALL" ? "Todos" : st === "PAID" ? "PAID (Liberados)" : "Pendentes"}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto rounded-md border border-zinc-200">
        <table className="min-w-full divide-y divide-zinc-200 text-sm">
          <thead className="bg-zinc-100/90 text-left font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600">
            <tr>
              <th className="px-3 py-2.5">CNPJ / Empresa</th>
              <th className="px-3 py-2.5 text-center">Competência</th>
              <th className="px-3 py-2.5 text-right">Faturamento</th>
              <th className="px-3 py-2.5 text-right">R$ Recuperável</th>
              <th className="px-3 py-2.5 text-center">Status Mensal</th>
              <th className="px-3 py-2.5 text-right">Acesso</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-3 py-6 text-center text-xs text-slate-500">
                  Nenhum CNPJ auditado encontrado neste filtro.
                </td>
              </tr>
            ) : (
              filtered.map((row) => (
                <tr key={row.cnpj} className="hover:bg-slate-50">
                  <td className="px-3 py-2.5">
                    <div className="font-semibold text-slate-900">{row.company_name}</div>
                    <div className="font-mono text-xs text-slate-500 tabular-nums">
                      {formatCnpj(row.cnpj)} • {row.audits_count} auditoria(s)
                    </div>
                  </td>
                  <td className="px-3 py-2.5 text-center font-mono text-xs text-slate-700">
                    {formatCompetency(row.latest_competency)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums text-slate-700">
                    {formatCentsToBrl(row.total_commercial_revenue_cents)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono font-bold tabular-nums text-emerald-800">
                    {formatCentsToBrl(row.total_recoverable_cents)}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    {row.monthly_status === "PAID" ? (
                      <span className="inline-flex items-center gap-1 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-800">
                        <CheckCircle2 className="h-3 w-3" />
                        PAID
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-sm border border-amber-300/80 bg-amber-50/75 px-2 py-0.5 font-mono text-[11px] font-bold text-amber-800">
                        <Lock className="h-3 w-3" />
                        {row.monthly_status}
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <Link
                      href={`/audits/${row.latest_public_token}`}
                      className="inline-flex items-center gap-1 rounded-md bg-obsidian px-3 py-1.5 text-xs font-semibold text-ice hover:bg-graphite"
                    >
                      <FileCheck2 className="h-3.5 w-3.5" />
                      Abrir Dossiê
                    </Link>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
