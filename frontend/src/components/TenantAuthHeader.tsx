"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Building2, LogIn, LogOut, Settings2, X } from "lucide-react";
import {
  AUTH_EVENT_NAME,
  AuthSession,
  OPEN_AUTH_MODAL_EVENT,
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
            className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget) setAuthModalOpen(false);
            }}
          >
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby="auth-modal-title"
              className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
            >
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h3 id="auth-modal-title" className="text-base font-bold text-slate-900">
                  {mode === "login"
                    ? "Entrar na Carteira do Escritório"
                    : "Criar Conta do Escritório"}
                </h3>
                <button
                  type="button"
                  onClick={() => setAuthModalOpen(false)}
                  aria-label="Fechar modal"
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg bg-slate-100 p-1 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => {
                    setErrorMsg(null);
                    setMode("login");
                  }}
                  className={`rounded-md py-1.5 transition ${
                    mode === "login"
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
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
                  className={`rounded-md py-1.5 transition ${
                    mode === "register"
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Criar Conta
                </button>
              </div>

              <form onSubmit={handleAuthSubmit} className="mt-4 space-y-3">
                {mode === "register" && (
                  <>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">
                        Nome do Escritório / Empresa
                      </label>
                      <input
                        type="text"
                        required
                        minLength={2}
                        value={firmName}
                        onChange={(e) => setFirmName(e.target.value)}
                        placeholder="Ex: Silva & Associados Contabilidade"
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">
                        CNPJ do Escritório (opcional)
                      </label>
                      <input
                        type="text"
                        value={cnpj}
                        onChange={(e) => setCnpj(e.target.value)}
                        placeholder="00.000.000/0001-00 (opcional)"
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
                      />
                    </div>
                  </>
                )}

                <div>
                  <label className="block text-xs font-semibold text-slate-700">E-mail</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="contato@escritorio.com.br"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Senha</label>
                  <input
                    type="password"
                    required
                    minLength={mode === "register" ? 8 : 1}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={mode === "register" ? "Mínimo 8 caracteres" : "Sua senha"}
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
                  />
                </div>

                {errorMsg && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{errorMsg}</p>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-xl bg-slate-900 py-2.5 text-sm font-bold text-white transition hover:bg-indigo-800 disabled:opacity-60"
                >
                  {loading
                    ? "Processando..."
                    : mode === "login"
                    ? "Entrar no Painel"
                    : "Criar Conta e Entrar"}
                </button>
              </form>
            </div>
          </div>,
          document.body
        )
      : null;

  const brandingModal =
    mounted && brandingModalOpen
      ? createPortal(
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
            onClick={(e) => {
              if (e.target === e.currentTarget) setBrandingModalOpen(false);
            }}
          >
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby="branding-modal-title"
              className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
            >
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h3 id="branding-modal-title" className="text-base font-bold text-slate-900">
                  Configurar Cabeçalho White-Label (PDF)
                </h3>
                <button
                  type="button"
                  onClick={() => setBrandingModalOpen(false)}
                  aria-label="Fechar modal"
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <form onSubmit={handleBrandingSubmit} className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Nome do Escritório Contábil (Cabeçalho & Rodapé do PDF)
                  </label>
                  <input
                    type="text"
                    required
                    value={wlName}
                    onChange={(e) => setWlName(e.target.value)}
                    placeholder="Ex: Silva & Associados Contabilidade"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    CNPJ do Escritório Contábil
                  </label>
                  <input
                    type="text"
                    required
                    value={wlCnpj}
                    onChange={(e) => setWlCnpj(e.target.value)}
                    placeholder="00.000.000/0001-00"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900"
                  />
                </div>
                {errorMsg && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{errorMsg}</p>
                )}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-xl bg-emerald-600 py-2.5 text-sm font-bold text-white hover:bg-emerald-500 disabled:opacity-60"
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
            <div className="hidden items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50/70 px-2.5 py-1 text-xs md:flex">
              <Building2 className="h-3.5 w-3.5 text-emerald-700" />
              <div className="leading-tight">
                <p className="font-bold text-slate-900">{session.tenant.firm_name}</p>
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
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Settings2 className="h-3.5 w-3.5 text-indigo-600" />
              White-Label PDF
            </button>
            <button
              type="button"
              onClick={() => saveAuthSession(null)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-700"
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
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
          >
            <LogIn className="h-3.5 w-3.5 text-indigo-600" />
            Entrar / Criar Conta
          </button>
        )}
      </div>

      {authModal}
      {brandingModal}
    </>
  );
}
