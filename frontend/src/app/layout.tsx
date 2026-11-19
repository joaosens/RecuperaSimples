import type { Metadata } from "next";
import Link from "next/link";
import { ShieldCheck, Search, LayoutDashboard } from "lucide-react";
import { TenantAuthHeader } from "@/components/TenantAuthHeader";
import "./globals.css";

export const metadata: Metadata = {
  title: "RecuperaSimples XML | Auditoria Determinística PGDAS-D",
  description:
    "Motor determinístico de auditoria e recuperação de PIS/COFINS Monofásico e ICMS-ST para o Simples Nacional (Anexo I).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-slate-50 text-slate-900">
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
            <Link href="/" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-900 text-emerald-400 shadow-sm">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <span className="text-base font-extrabold tracking-tight text-slate-900">
                  Recupera<span className="text-emerald-600">Simples</span>{" "}
                  <span className="font-mono text-xs font-semibold text-indigo-700">XML</span>
                </span>
                <p className="text-[11px] text-slate-500">
                  Auditoria Fiscal Determinística • Simples Nacional Anexo I
                </p>
              </div>
            </Link>

            <nav className="flex flex-wrap items-center gap-2 sm:gap-3">
              <Link
                href="/"
                className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 hover:text-slate-900"
              >
                <LayoutDashboard className="h-4 w-4 text-indigo-600" />
                Diagnóstico & Carteira
              </Link>
              <Link
                href="/tools/ncm"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-800 transition hover:border-emerald-400 hover:bg-emerald-50/50"
              >
                <Search className="h-4 w-4 text-emerald-600" />
                Consulta NCM Gratuita
              </Link>
              <TenantAuthHeader />
            </nav>
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6">{children}</main>

        <footer className="mt-16 border-t border-slate-200 bg-white py-6">
          <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-2 px-4 text-xs text-slate-500 sm:flex-row sm:items-center sm:px-6">
            <p>
              RecuperaSimples XML • Apuração 100% determinística via LC 123/2006 e Leis Federais Monofásicas.
            </p>
            <p className="font-mono text-[11px] text-slate-400">
              Zero IA na classificação fiscal • Valores processados em centavos inteiros
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
