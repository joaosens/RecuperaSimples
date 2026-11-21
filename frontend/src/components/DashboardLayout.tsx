"use client";

import React, { useId } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, Search } from "lucide-react";
import { TenantAuthHeader } from "@/components/TenantAuthHeader";

function SensLabsMonogram() {
  const uid = useId().replace(/:/g, "");
  const lightId = `sl-rec-light-${uid}`;
  const shadeId = `sl-rec-shade-${uid}`;

  return (
    <svg
      viewBox="0 0 100 100"
      fill="none"
      className="h-5 w-5 shrink-0"
      aria-hidden="true"
    >
      <defs>
        <linearGradient
          id={lightId}
          x1="12"
          y1="8"
          x2="88"
          y2="92"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#fafafa" />
          <stop offset="35%" stopColor="#e4e4e7" />
          <stop offset="65%" stopColor="#a1a1aa" />
          <stop offset="100%" stopColor="#e4e4e7" />
        </linearGradient>
        <linearGradient
          id={shadeId}
          x1="88"
          y1="12"
          x2="14"
          y2="88"
          gradientUnits="userSpaceOnUse"
        >
          <stop offset="0%" stopColor="#e4e4e7" />
          <stop offset="50%" stopColor="#a1a1aa" />
          <stop offset="100%" stopColor="#d4d4d8" />
        </linearGradient>
      </defs>
      <path
        fillRule="evenodd"
        clipRule="evenodd"
        d="M49 8L13 28.8V45.4L44.2 63.4V74.8L13 56.8V71.2L50 92.6L87 71.2V42.8L76.6 48.8V65.2L55.8 77.2V68.6L49 72.5V60.2L23.4 45.4V34.8L41.8 24.2V45.4L49 49.5V8ZM25.2 35.8L34.6 41.2V30.4L25.2 35.8Z"
        fill={`url(#${lightId})`}
      />
      <path
        d="M55.8 11.9L66.2 17.9V62.4L55.8 68.4V11.9Z"
        fill={`url(#${shadeId})`}
      />
    </svg>
  );
}

export function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  if (pathname?.startsWith("/login")) {
    return <div className="min-h-screen">{children}</div>;
  }

  const isHome = pathname === "/" || pathname?.startsWith("/audits/");
  const isNcm = pathname?.startsWith("/tools/ncm");

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      {/* Blueprint Engineering Sub-bar */}
      <div className="border-b border-zinc-200 bg-zinc-100">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-slate-500 sm:px-6">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-700">SENS LABS</span>
            <span>{'//'}</span>
            <span>TAX-01 // PGDAS-D ANEXO I</span>
          </div>
          <span className="hidden sm:inline">
            AUDITORIA FISCAL DETERMINÍSTICA • LC 123/2006
          </span>
        </div>
      </div>

      {/* Main Sticky Factory Header */}
      <header className="sticky top-0 z-30 border-b border-zinc-200 bg-zinc-100/90 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-md border border-steel/40 bg-obsidian shadow-xs">
              <SensLabsMonogram />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display text-base font-bold tracking-tight text-slate-900">
                  RecuperaSimples
                </span>
                <span className="rounded-sm border border-zinc-300 bg-white px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-slate-700">
                  XML
                </span>
              </div>
              <p className="hidden text-[11px] text-slate-500 sm:block">
                Auditoria Fiscal Determinística • Simples Nacional Anexo I
              </p>
            </div>
          </Link>

          <nav className="flex flex-wrap items-center gap-1.5 sm:gap-2">
            <Link
              href="/"
              className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-xs font-semibold transition-colors ${
                isHome
                  ? "border-obsidian bg-obsidian text-ice shadow-2xs"
                  : "border-transparent text-slate-600 hover:border-zinc-200 hover:bg-zinc-200/70 hover:text-slate-900"
              }`}
            >
              <LayoutDashboard className="h-3.5 w-3.5" />
              Diagnóstico &amp; Carteira
            </Link>
            <Link
              href="/tools/ncm"
              className={`inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-xs font-semibold transition-colors ${
                isNcm
                  ? "border-obsidian bg-obsidian text-ice shadow-2xs"
                  : "border-zinc-300 bg-white text-slate-700 hover:bg-zinc-200/60 hover:text-slate-900"
              }`}
            >
              <Search className="h-3.5 w-3.5" />
              Consulta NCM Gratuita
            </Link>
            <TenantAuthHeader />
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-7 sm:px-6">
        {children}
      </main>

      <footer className="mt-auto border-t border-zinc-200 bg-zinc-100/80 py-5">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-2 px-4 text-xs text-slate-600 sm:flex-row sm:items-center sm:px-6">
          <p>
            RecuperaSimples XML • Apuração 100% determinística via LC 123/2006 e Leis Federais Monofásicas.
          </p>
          <p className="font-mono text-[11px] uppercase tracking-wider text-slate-500">
            SENS LABS // CENTAVOS INTEIROS • ZERO IA NA CLASSIFICAÇÃO
          </p>
        </div>
      </footer>
    </div>
  );
}
