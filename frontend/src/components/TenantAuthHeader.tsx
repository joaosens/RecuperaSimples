"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import Link from "next/link";
import { Building2, LogIn, LogOut, Settings2, Sparkles, X } from "lucide-react";
import {
  AUTH_EVENT_NAME,
  AuthSession,
  OPEN_AUTH_MODAL_EVENT,
  demoLoginTenant,
  getStoredAuthSession,
  loginTenant,
  registerTenant,
  saveAuthSession,
  updateTenantBranding,
} from "@/lib/api";
import { formatCnpj } from "@/lib/formatters";

export function TenantAuthHeader() {
  const [mounted, setMounted] = useState(false);
  const [session, setSession] = useState<AuthSession | null>(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [brandingModalOpen, setBrandingModalOpen] = useState(false);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [firmName, setFirmName] = useState("");
  const [cnpj, setCnpj] = useState("");

  const [wlName, setWlName] = useState("");
  const [wlCnpj, setWlCnpj] = useState("");

  useEffect(() => {
    setMounted(true);
    const sync = () => {
      const s = getStoredAuthSession();
      setSession(s);
      if (s) {
        setWlName(s.tenant.firm_name);
        setWlCnpj(s.tenant.firm_cnpj ? formatCnpj(s.tenant.firm_cnpj) : "");
      }
    };
    sync();
    const onOpenAuthModal = (event: Event) => {
      const customEvent = event as CustomEvent<{ mode?: "login" | "register" }>;
      setMode(customEvent.detail?.mode ?? "register");
      setErrorMsg(null);
      setAuthModalOpen(true);
    };
    window.addEventListener(AUTH_EVENT_NAME, sync);
    window.addEventListener(OPEN_AUTH_MODAL_EVENT, onOpenAuthModal);
    return () => {
      window.removeEventListener(AUTH_EVENT_NAME, sync);
      window.removeEventListener(OPEN_AUTH_MODAL_EVENT, onOpenAuthModal);
    };
  }, []);

  useEffect(() => {
    if (!authModalOpen && !brandingModalOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setAuthModalOpen(false);
        setBrandingModalOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [authModalOpen, brandingModalOpen]);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setLoading(true);
      setErrorMsg(null);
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
      setAuthModalOpen(false);
      setPassword("");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Falha na autenticação.");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async () => {
    try {
      setLoading(true);
      setErrorMsg(null);
      await demoLoginTenant();
      setAuthModalOpen(false);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Falha no acesso demo.");
    } finally {
      setLoading(false);
    }
  };

  const handleBrandingSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setLoading(true);
      setErrorMsg(null);
      await updateTenantBranding({ firm_name: wlName, firm_cnpj: wlCnpj });
      setBrandingModalOpen(false);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao salvar White-Label.");
    } finally {
      setLoading(false);
    }
  };

  const authModal =
    mounted && authModalOpen
      ? createPortal(
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-obsidian/80 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget) setAuthModalOpen(false);
            }}
          >
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby="auth-modal-title"
              className="relative w-full max-w-md rounded-md border border-steel/40 bg-graphite p-6 text-ice shadow-2xl"
            >
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-titanium/65 to-transparent"
              />
              <div className="flex items-center justify-between border-b border-steel/25 pb-3">
                <div>
                  <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-titanium">
                    SENS LABS // GATEWAY
                  </span>
                  <h3 id="auth-modal-title" className="font-display text-base font-bold text-ice">
                    {mode === "login"
                      ? "Entrar na Carteira do Escritório"
                      : "Criar Conta do Escritório"}
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setAuthModalOpen(false)}
                  aria-label="Fechar modal"
                  className="rounded-md p-1 text-titanium hover:bg-elevated hover:text-ice"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-1.5 rounded-md border border-steel/35 bg-obsidian p-1 font-mono text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => {
                    setErrorMsg(null);
                    setMode("login");
                  }}
                  className={`rounded-sm py-1.5 transition ${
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
                  className={`rounded-sm py-1.5 transition ${
                    mode === "register"
                      ? "bg-elevated text-ice shadow-xs"
                      : "text-titanium hover:text-ice"
                  }`}
                >
                  Criar Conta
                </button>
              </div>

              <form onSubmit={handleAuthSubmit} className="mt-4 space-y-3">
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
                        className="mt-1 w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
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
                        className="mt-1 w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 font-mono text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                      />
                    </div>
                  </>
                )}

                <div>
                  <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                    E-mail
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="contato@escritorio.com.br"
                    className="mt-1 w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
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
                    className="mt-1 w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice placeholder:text-steel focus:border-silver focus:outline-none"
                  />
                </div>

                {errorMsg && (
                  <p className="rounded-md border border-rose-500/40 bg-rose-950/40 px-3 py-2 text-xs text-rose-200">
                    {errorMsg}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-md border border-silver/30 bg-ice py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian transition hover:bg-silver disabled:opacity-60"
                >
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
                  className="flex w-full items-center justify-center gap-1.5 rounded-md border border-emerald-500/35 bg-emerald-950/30 py-2 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-950/50 disabled:opacity-60"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Acesso Rápido: Entrar com Escritório Contábil Demo (1 Clique)
                </button>
              </form>

              <div className="mt-4 border-t border-steel/25 pt-3 text-center">
                <Link
                  href="/login"
                  onClick={() => setAuthModalOpen(false)}
                  className="font-mono text-[11px] text-titanium hover:text-ice"
                >
                  Abrir tela completa de autenticação &rarr;
                </Link>
              </div>
            </div>
          </div>,
          document.body
        )
      : null;

  const brandingModal =
    mounted && brandingModalOpen
      ? createPortal(
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-obsidian/80 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget) setBrandingModalOpen(false);
            }}
          >
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby="branding-modal-title"
              className="relative w-full max-w-md rounded-md border border-steel/40 bg-graphite p-6 text-ice shadow-2xl"
            >
              <div className="flex items-center justify-between border-b border-steel/25 pb-3">
                <h3 id="branding-modal-title" className="font-display text-base font-bold text-ice">
                  Configurar Cabeçalho White-Label (PDF)
                </h3>
                <button
                  type="button"
                  onClick={() => setBrandingModalOpen(false)}
                  aria-label="Fechar modal"
                  className="rounded-md p-1 text-titanium hover:bg-elevated hover:text-ice"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <form onSubmit={handleBrandingSubmit} className="mt-4 space-y-3">
                <div>
                  <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                    Nome do Escritório Contábil (PDF)
                  </label>
                  <input
                    type="text"
                    required
                    value={wlName}
                    onChange={(e) => setWlName(e.target.value)}
                    placeholder="Ex: Silva & Associados Contabilidade"
                    className="mt-1 w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 text-sm text-ice focus:border-silver focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-titanium">
                    CNPJ do Escritório Contábil
                  </label>
                  <input
                    type="text"
                    required
                    value={wlCnpj}
                    onChange={(e) => setWlCnpj(e.target.value)}
                    placeholder="00.000.000/0001-00"
                    className="mt-1 w-full rounded-md border border-steel/45 bg-obsidian px-3 py-2 font-mono text-sm text-ice focus:border-silver focus:outline-none"
                  />
                </div>
                {errorMsg && (
                  <p className="rounded-md border border-rose-500/40 bg-rose-950/40 px-3 py-2 text-xs text-rose-200">
                    {errorMsg}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-md border border-silver/30 bg-ice py-2.5 text-xs font-bold uppercase tracking-wider text-obsidian hover:bg-silver disabled:opacity-60"
                >
                  {loading ? "Salvando..." : "Salvar Marca White-Label"}
                </button>
              </form>
            </div>
          </div>,
          document.body
        )
      : null;

  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        {session ? (
          <>
            <div className="hidden items-center gap-2 rounded-md border border-emerald-300/80 bg-emerald-50/75 px-2.5 py-1 text-xs md:flex">
              <Building2 className="h-3.5 w-3.5 text-emerald-800" />
              <div className="leading-tight">
                <p className="font-semibold text-slate-900">{session.tenant.firm_name}</p>
                <p className="font-mono text-[10px] text-slate-600">
                  {session.tenant.firm_cnpj
                    ? `CNPJ ${formatCnpj(session.tenant.firm_cnpj)}`
                    : session.user.email}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                setWlName(session.tenant.firm_name);
                setWlCnpj(session.tenant.firm_cnpj ? formatCnpj(session.tenant.firm_cnpj) : "");
                setErrorMsg(null);
                setBrandingModalOpen(true);
              }}
              className="inline-flex items-center gap-1 rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-zinc-200/60"
            >
              <Settings2 className="h-3.5 w-3.5 text-slate-600" />
              White-Label PDF
            </button>
            <button
              type="button"
              onClick={() => saveAuthSession(null)}
              className="inline-flex items-center gap-1 rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:border-rose-300 hover:bg-rose-50/75 hover:text-rose-800"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sair
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={() => {
              setErrorMsg(null);
              setMode("login");
              setAuthModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-zinc-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-zinc-200/60"
          >
            <LogIn className="h-3.5 w-3.5 text-slate-700" />
            Entrar / Criar Conta
          </button>
        )}
      </div>

      {authModal}
      {brandingModal}
    </>
  );
}
