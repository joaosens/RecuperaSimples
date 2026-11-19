"use client";

import { useEffect, useState } from "react";
import { Building2, LogIn, LogOut, Settings2, Sparkles, X } from "lucide-react";
import {
  AUTH_EVENT_NAME,
  AuthSession,
  demoLogin,
  getStoredAuthSession,
  loginTenant,
  registerTenant,
  saveAuthSession,
  updateTenantBranding,
} from "@/lib/api";
import { formatCnpj } from "@/lib/formatters";

const isProduction = process.env.NEXT_PUBLIC_ENV === "production";

export function TenantAuthHeader() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [brandingModalOpen, setBrandingModalOpen] = useState(false);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [firmName, setFirmName] = useState("");
  const [firmCnpj, setFirmCnpj] = useState("");
  const [fullName, setFullName] = useState("");

  const [wlName, setWlName] = useState("");
  const [wlCnpj, setWlCnpj] = useState("");

  useEffect(() => {
    const sync = () => {
      const s = getStoredAuthSession();
      setSession(s);
      if (s) {
        setWlName(s.tenant.firm_name);
        setWlCnpj(formatCnpj(s.tenant.firm_cnpj));
      }
    };
    sync();
    window.addEventListener(AUTH_EVENT_NAME, sync);
    return () => window.removeEventListener(AUTH_EVENT_NAME, sync);
  }, []);

  const handleDemoLogin = async () => {
    try {
      setLoading(true);
      setErrorMsg(null);
      await demoLogin();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao entrar na conta demo.");
    } finally {
      setLoading(false);
    }
  };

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
          firm_cnpj: firmCnpj,
          full_name: fullName,
          email,
          password,
        });
      }
      setAuthModalOpen(false);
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
                  CNPJ {formatCnpj(session.tenant.firm_cnpj)}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                setWlName(session.tenant.firm_name);
                setWlCnpj(formatCnpj(session.tenant.firm_cnpj));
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
          <>
            {!isProduction && (
              <button
                type="button"
                disabled={loading}
                onClick={handleDemoLogin}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-500 disabled:opacity-60"
              >
                <Sparkles className="h-3.5 w-3.5" />
                {loading ? "Entrando..." : "Entrar com Conta Demo Populada"}
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                setErrorMsg(null);
                setAuthModalOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              <LogIn className="h-3.5 w-3.5 text-indigo-600" />
              Login / Criar Escritório
            </button>
          </>
        )}
      </div>

      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h3 className="text-base font-bold text-slate-900">
                {mode === "login"
                  ? "Acesso do Escritório Contábil"
                  : "Cadastrar Escritório (Multi-Tenant)"}
              </h3>
              <button
                type="button"
                onClick={() => setAuthModalOpen(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg bg-slate-100 p-1 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setMode("login")}
                className={`rounded-md py-1.5 ${
                  mode === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                Entrar
              </button>
              <button
                type="button"
                onClick={() => setMode("register")}
                className={`rounded-md py-1.5 ${
                  mode === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                Cadastrar Escritório
              </button>
            </div>

            <form onSubmit={handleAuthSubmit} className="mt-4 space-y-3">
              {mode === "register" && (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">
                      Nome do Escritório Contábil
                    </label>
                    <input
                      type="text"
                      required
                      value={firmName}
                      onChange={(e) => setFirmName(e.target.value)}
                      placeholder="Ex: Silva & Associados Contabilidade"
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">
                        CNPJ do Escritório
                      </label>
                      <input
                        type="text"
                        required
                        value={firmCnpj}
                        onChange={(e) => setFirmCnpj(e.target.value)}
                        placeholder="00.000.000/0001-00"
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700">
                        Seu Nome Completo
                      </label>
                      <input
                        type="text"
                        required
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Contador(a) Sócio(a)"
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                      />
                    </div>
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
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Senha</label>
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              {errorMsg && (
                <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{errorMsg}</p>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-slate-900 py-2.5 text-sm font-bold text-white hover:bg-indigo-800 disabled:opacity-60"
              >
                {loading ? "Processando..." : mode === "login" ? "Entrar no Painel" : "Criar Carteira"}
              </button>
            </form>
          </div>
        </div>
      )}

      {brandingModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h3 className="text-base font-bold text-slate-900">
                Configurar Cabeçalho White-Label (PDF)
              </h3>
              <button
                type="button"
                onClick={() => setBrandingModalOpen(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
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
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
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
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm"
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
        </div>
      )}
    </>
  );
}
