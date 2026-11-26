"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, KeyRound, Lock, ShieldAlert, Sparkles, UserPlus } from "lucide-react";
import { AuthLayout } from "@/components/AuthLayout";
import { demoLoginTenant, loginTenant, registerTenant } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [firmName, setFirmName] = useState("");
  const [cnpj, setCnpj] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await loginTenant({ email, password });
      } else {
        await registerTenant({
          firm_name: firmName,
          cnpj: cnpj.trim() || undefined,
          email,
          password,
        });
      }
      router.push("/");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Falha na autenticação.");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    setErrorMsg(null);
    setLoading(true);
    try {
      await demoLoginTenant();
      router.push("/");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Falha no acesso demo.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      productName="RecuperaSimples XML"
      productCode="TAX-01"
      moduleTag="AUTH GATE // CONTABILIDADES"
      eyebrow="AUDITORIA FISCAL ANEXO I"
      title="Carteira do Escritório Contábil"
      subtitle="Acesse sua carteira multi-tenant de diagnósticos PGDAS-D, histórico de CNPJs e configuração White-Label."
      domain="recuperasimples.senslabs.com.br"
    >
      <div className="space-y-5">
        <div className="grid grid-cols-2 gap-1.5 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
          <button
            type="button"
            onClick={() => {
              setErrorMsg(null);
              setMode("login");
            }}
            className={`rounded-sm py-2 transition ${
              mode === "login"
                ? "bg-elevated text-ice shadow-xs"
                : "text-titanium hover:text-ice"
            }`}
          >
            Entrar
          </button>
          <button
            type="button"
            onClick={() => {
              setErrorMsg(null);
              setMode("register");
            }}
            className={`rounded-sm py-2 transition ${
              mode === "register"
                ? "bg-elevated text-ice shadow-xs"
                : "text-titanium hover:text-ice"
            }`}
          >
            Criar Conta
          </button>
        </div>

        {errorMsg && (
          <div className="flex items-start gap-2 rounded-md border border-rose-500/40 bg-rose-950/40 px-3.5 py-2.5 text-xs font-medium text-rose-200">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                  Nome do Escritório / Empresa
                </label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={firmName}
                  onChange={(e) => setFirmName(e.target.value)}
                  placeholder="Ex: Silva & Associados Contabilidade"
                  className="mt-1.5 w-full rounded-md border border-steel/45 bg-obsidian px-3.5 py-2.5 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                />
              </div>
              <div>
                <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                  CNPJ do Escritório (opcional)
                </label>
                <input
                  type="text"
                  value={cnpj}
                  onChange={(e) => setCnpj(e.target.value)}
                  placeholder="00.000.000/0001-00"
                  className="mt-1.5 w-full rounded-md border border-steel/45 bg-obsidian px-3.5 py-2.5 font-mono text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                />
              </div>
            </>
          )}

          <div>
            <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              E-mail Corporativo
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="contato@escritorio.com.br"
              className="mt-1.5 w-full rounded-md border border-steel/45 bg-obsidian px-3.5 py-2.5 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
            />
          </div>

          <div>
            <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
              Senha
            </label>
            <input
              type="password"
              required
              minLength={mode === "register" ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === "register" ? "Mínimo 8 caracteres" : "Sua senha"}
              className="mt-1.5 w-full rounded-md border border-steel/45 bg-obsidian px-3.5 py-2.5 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-md border border-silver/30 bg-ice px-4 py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-silver disabled:opacity-60"
          >
            {mode === "login" ? (
              <KeyRound className="h-4 w-4" />
            ) : (
              <UserPlus className="h-4 w-4" />
            )}
            {loading
              ? "Processando..."
              : mode === "login"
                ? "Entrar no Painel"
                : "Criar Conta e Entrar"}
          </button>

          <button
            type="button"
            disabled={loading}
            onClick={() => void handleDemoLogin()}
            className="flex w-full items-center justify-center gap-2 rounded-md border border-emerald-500/35 bg-emerald-950/30 px-4 py-2 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-950/50 disabled:opacity-60"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Acesso Rápido: Entrar com Escritório Contábil Demo (1 Clique)
          </button>
        </form>

        <div className="flex items-center justify-between border-t border-steel/25 pt-4 text-xs">
          <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-titanium">
            <Lock className="h-3.5 w-3.5 text-emerald-400/80" />
            JWT Multi-Tenant Isolado
          </span>
          <Link
            href="/"
            className="inline-flex items-center gap-1 font-mono text-[11px] font-semibold text-silver hover:text-ice"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Diagnóstico Aberto
          </Link>
        </div>
      </div>
    </AuthLayout>
  );
}
