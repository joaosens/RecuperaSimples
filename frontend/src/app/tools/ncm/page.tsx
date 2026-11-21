"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Search, ShieldAlert, UploadCloud } from "lucide-react";
import { NcmSearchResultItem, searchNcm } from "@/lib/api";

const QUICK_QUERIES = [
  "cerveja",
  "dipirona",
  "protetor solar",
  "pneu",
  "bateria",
  "33069000",
  "22021000",
  "30049099",
];

export default function NcmToolsPage() {
  const [query, setQuery] = useState("cerveja");
  const [results, setResults] = useState<NcmSearchResultItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const runSearch = async (term: string) => {
    try {
      setLoading(true);
      setErrorMsg(null);
      const data = await searchNcm(term);
      setResults(data.results);
    } catch (err) {
      setResults([]);
      setErrorMsg(err instanceof Error ? err.message : "Erro ao consultar catálogo NCM.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runSearch("cerveja");
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runSearch(query);
  };

  return (
    <div className="grid gap-8 lg:grid-cols-[1.45fr_0.75fr] lg:items-start">
      <div className="space-y-6">
        <div className="space-y-2">
          <span className="inline-flex items-center rounded-sm border border-zinc-300 bg-zinc-100 px-3 py-1 font-mono text-[11px] font-bold uppercase tracking-wider text-slate-800">
            Consultor Gratuito • Base Legal Federal 100% Determinística
          </span>
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Consulta Rápida de NCM Monofásico no Simples Nacional
          </h1>
          <p className="text-sm text-slate-600">
            Digite o código NCM (8 dígitos) ou o nome do produto (ex: <em>cerveja</em>,{" "}
            <em>dipirona</em>, <em>pneu</em>, <em>33069000</em>) para verificar se há alíquota zero de PIS/COFINS na revenda.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Busque por NCM (ex: 30049099) ou produto (ex: refrigerante, bateria)..."
              className="w-full rounded-md border border-zinc-300 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 shadow-2xs focus:border-obsidian focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="rounded-md bg-obsidian px-5 py-2.5 text-sm font-bold text-ice shadow-2xs transition hover:bg-graphite disabled:opacity-60"
          >
            {loading ? "Buscando..." : "Consultar NCM"}
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-xs font-medium text-slate-500">Testes rápidos:</span>
          {QUICK_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => {
                setQuery(q);
                runSearch(q);
              }}
              className="rounded-sm border border-zinc-300 bg-white px-2.5 py-1 font-mono text-xs text-slate-700 hover:border-obsidian hover:bg-zinc-100"
            >
              {q}
            </button>
          ))}
        </div>

        <div className="space-y-3">
          {errorMsg && (
            <div className="rounded-md border border-rose-300/80 bg-rose-50/75 p-4 text-xs font-medium text-rose-800">
              {errorMsg}
            </div>
          )}
          {results.length === 0 && !loading && !errorMsg ? (
            <div className="rounded-md border border-zinc-200 bg-white p-6 text-center text-sm text-slate-500">
              Nenhum produto ou regra encontrada para &ldquo;{query}&rdquo;. Informe os 8 dígitos do NCM para checagem exata.
            </div>
          ) : (
            results.map((item) => (
              <div
                key={`${item.ncm_code}-${item.description}`}
                className="rounded-md border border-zinc-200 bg-white p-5 shadow-2xs"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-sm border border-zinc-300 bg-zinc-100 px-2 py-0.5 font-mono text-xs font-bold text-slate-900 tabular-nums">
                        NCM {item.formatted_ncm}
                      </span>
                      <span className="text-xs font-medium text-slate-500">
                        {item.sector_label}
                      </span>
                    </div>
                    <h3 className="mt-2 font-display text-base font-bold text-slate-900">
                      {item.description}
                    </h3>
                  </div>

                  {item.is_monofasico ? (
                    <span className="inline-flex items-center gap-1.5 rounded-sm border border-emerald-300/80 bg-emerald-50/75 px-2.5 py-1 font-mono text-xs font-bold text-emerald-800">
                      <CheckCircle2 className="h-4 w-4" />
                      {item.status_label}
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 rounded-sm border border-zinc-300 bg-zinc-100 px-2.5 py-1 font-mono text-xs font-bold text-slate-700">
                      <ShieldAlert className="h-4 w-4 text-amber-600" />
                      {item.status_label}
                    </span>
                  )}
                </div>

                <div className="mt-3 rounded-md border border-zinc-200 bg-slate-50 p-3 text-xs text-slate-700">
                  <p>
                    <strong>Fundamentação:</strong> {item.legal_basis}
                  </p>
                  <p className="mt-1 text-slate-600">{item.notes}</p>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Banner Lateral CTA — Sens Labs Obsidian */}
      <aside className="sticky top-24 rounded-md border border-steel/45 bg-obsidian p-6 text-ice shadow-lg">
        <div className="flex h-11 w-11 items-center justify-center rounded-md border border-emerald-500/35 bg-emerald-950/40 text-emerald-400">
          <UploadCloud className="h-6 w-6" />
        </div>
        <h2 className="mt-4 font-display text-xl font-bold">
          Quer auditar todas as notas fiscais da sua empresa automaticamente?
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-silver/80">
          Suba o arquivo <span className="font-mono text-emerald-300">.ZIP</span> com as NF-es e NFC-es dos últimos meses e descubra exatamente quanto foi pago a maior no DAS — com relatório pronto para retificar no PGDAS-D.
        </p>
        <Link
          href="/"
          className="mt-5 flex w-full items-center justify-center gap-2 rounded-md bg-emerald-600 px-4 py-3 text-sm font-bold text-white transition hover:bg-emerald-700"
        >
          Subir ZIP de XMLs Agora
          <ArrowRight className="h-4 w-4" />
        </Link>
      </aside>
    </div>
  );
}
