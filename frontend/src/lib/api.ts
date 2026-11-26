/** Cliente HTTP tipado para a API FastAPI do RecuperaSimples XML com JWT multi-tenant. */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const AUTH_STORAGE_KEY = "recuperasimples_auth_session";
export const AUTH_EVENT_NAME = "recuperasimples-auth-changed";
export const OPEN_AUTH_MODAL_EVENT = "recuperasimples-open-auth-modal";

export function openAuthModal(mode: "login" | "register" = "register"): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(
    new CustomEvent<{ mode: "login" | "register" }>(OPEN_AUTH_MODAL_EVENT, {
      detail: { mode },
    })
  );
}

export interface TenantSummary {
  id: number;
  slug: string;
  firm_name: string;
  firm_cnpj: string;
  plan_status: string;
  created_at: string;
}

export interface TenantUser {
  id: number;
  tenant_id: number;
  email: string;
  full_name: string;
  role: string;
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user: TenantUser;
  tenant: TenantSummary;
}

export interface TenantPortfolioClientRow {
  cnpj: string;
  company_name: string;
  audits_count: number;
  latest_public_token: string;
  latest_competency: string;
  total_commercial_revenue_cents: number;
  total_recoverable_cents: number;
  monthly_status: string;
  updated_at: string;
}

export interface TenantPortfolioResponse {
  tenant: TenantSummary;
  kpis: {
    total_cnpjs: number;
    total_audits: number;
    paid_audits: number;
    pending_audits: number;
    total_audited_revenue_cents: number;
    total_recoverable_cents: number;
  };
  clients: TenantPortfolioClientRow[];
}

export interface CheckoutPixResponse {
  public_token: string;
  payment_status: string;
  payment_provider: string;
  external_charge_id: string;
  amount_cents: number;
  pix_copy_paste: string;
  pix_qr_base64: string | null;
}

export interface CheckoutCardResponse {
  public_token: string;
  payment_status: string;
  payment_provider: string;
  preference_id: string;
  amount_cents: number;
  checkout_url: string;
}

export interface UnlockedNcmFinding {
  ncm_code: string;
  formatted_ncm: string;
  sector: string;
  sector_label: string;
  legal_basis: string;
  product_sample: string;
  items_count: number;
  audited_revenue_cents: number;
  monofasico_eligible: boolean;
  icms_st_eligible: boolean;
  pis_recoverable_cents: number;
  cofins_recoverable_cents: number;
  icms_st_recoverable_cents: number;
  total_credit_cents: number;
}

export interface LockedNcmFindingPreview {
  ncm_code: string;
  formatted_ncm: string;
  sector_hint: string;
  product_sample: string;
  items_count: number;
  is_locked: boolean;
}

export interface CompetencySummary {
  competency: string;
  revenue_normal_cents: number;
  revenue_mono_only_cents: number;
  revenue_st_only_cents: number;
  revenue_mono_and_st_cents: number;
  total_commercial_revenue_cents: number;
  monofasico_eligible_base_cents: number;
  icms_st_eligible_base_cents: number;
  das_original_cents: number;
  das_rectified_cents: number;
  pis_recoverable_cents: number;
  cofins_recoverable_cents: number;
  icms_st_recoverable_cents: number;
  principal_recoverable_cents: number;
  selic_factor_bps: number;
  selic_interest_cents: number;
  total_updated_cents: number;
  invoices_count: number;
  items_count: number;
}

export interface PublicAuditResponse {
  public_token: string;
  company_name: string;
  cnpj: string;
  rbt12_cents: number;
  anexo_bracket: number;
  nominal_rate_bps: number;
  effective_rate_bps: number;
  effective_rate_str: string;
  pis_share_bps: number;
  cofins_share_bps: number;
  icms_share_bps: number;
  already_segregated_pis_cofins: boolean;
  already_segregated_icms_st: boolean;
  total_commercial_revenue_cents: number;
  total_das_original_cents: number;
  total_das_rectified_cents: number;
  pis_recoverable_cents: number;
  cofins_recoverable_cents: number;
  icms_st_recoverable_cents: number;
  total_principal_cents: number;
  total_selic_cents: number;
  total_recoverable_cents: number;
  invoices_processed: number;
  items_processed: number;
  cancelled_ignored_count: number;
  duplicate_ignored_count: number;
  non_commercial_items_ignored_count: number;
  is_unlocked: boolean;
  payment_status: string;
  payment_provider: string | null;
  external_charge_id: string | null;
  pix_copy_paste: string | null;
  pix_qr_base64: string | null;
  white_label_firm_name: string | null;
  white_label_firm_cnpj: string | null;
  unlock_price_cents: number;
  unlocked_at: string | null;
  created_at: string;
  sample_unlocked_findings: UnlockedNcmFinding[];
  locked_findings_preview: LockedNcmFindingPreview[];
  total_findings_count: number;
  locked_findings_count: number;
  competencies: CompetencySummary[];
  locked_competencies_count: number;
}

export interface AuditListItem {
  public_token: string;
  company_name: string;
  cnpj: string;
  rbt12_cents: number;
  anexo_bracket: number;
  effective_rate_str: string;
  total_commercial_revenue_cents: number;
  total_recoverable_cents: number;
  invoices_processed: number;
  cancelled_ignored_count: number;
  is_unlocked: boolean;
  payment_status: string;
  source_label: string;
  created_at: string;
}

export interface AuditListResponse {
  kpis: {
    total_audits: number;
    unlocked_audits: number;
    total_audited_revenue_cents: number;
    total_credits_identified_cents: number;
  };
  audits: AuditListItem[];
}

export interface CreateAuditUploadResponse {
  public_token: string;
  company_name: string;
  total_recoverable_cents: number;
  invoices_processed: number;
  cancelled_ignored_count: number;
  is_unlocked: boolean;
}

export interface NcmSearchResultItem {
  ncm_code: string;
  formatted_ncm: string;
  is_monofasico: boolean;
  status_label: string;
  sector: string;
  sector_label: string;
  description: string;
  legal_basis: string;
  notes: string;
}

export interface NcmSearchResponse {
  query: string;
  total_results: intOrNumber;
  results: NcmSearchResultItem[];
}

type intOrNumber = number;

export function getStoredAuthSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as AuthSession;
  } catch {
    return null;
  }
}

export function saveAuthSession(session: AuthSession | null): void {
  if (typeof window === "undefined") return;
  if (session === null) {
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
  } else {
    window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
  }
  window.dispatchEvent(new Event(AUTH_EVENT_NAME));
}

function getAuthHeaders(extra?: HeadersInit): Headers {
  const headers = new Headers(extra);
  const session = getStoredAuthSession();
  if (session?.access_token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${session.access_token}`);
  }
  return headers;
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      const firstMsg = data.detail[0]?.msg;
      if (typeof firstMsg === "string") return firstMsg;
    }
  } catch {
    // ignore json parse failure
  }
  return `Erro HTTP ${res.status}`;
}

export async function loginTenant(params: {
  email: string;
  password: string;
}): Promise<AuthSession> {
  const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  const data = (await res.json()) as AuthSession;
  saveAuthSession(data);
  return data;
}

export async function registerTenant(params: {
  firm_name: string;
  cnpj?: string;
  email: string;
  password: string;
}): Promise<AuthSession> {
  const res = await fetch(`${API_BASE_URL}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      firm_name: params.firm_name,
      ...(params.cnpj?.trim() ? { cnpj: params.cnpj.trim() } : {}),
      email: params.email,
      password: params.password,
    }),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  const data = (await res.json()) as AuthSession;
  saveAuthSession(data);
  return data;
}

export async function demoLoginTenant(): Promise<AuthSession> {
  const res = await fetch(`${API_BASE_URL}/api/auth/demo-login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  const data = (await res.json()) as AuthSession;
  saveAuthSession(data);
  return data;
}

export async function updateTenantBranding(params: {
  firm_name: string;
  firm_cnpj: string;
}): Promise<TenantSummary> {
  const res = await fetch(`${API_BASE_URL}/api/tenant/branding`, {
    method: "PUT",
    headers: getAuthHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  const updated = (await res.json()) as TenantSummary;
  const current = getStoredAuthSession();
  if (current) {
    saveAuthSession({ ...current, tenant: updated });
  }
  return updated;
}

export async function fetchTenantPortfolio(): Promise<TenantPortfolioResponse> {
  const res = await fetch(`${API_BASE_URL}/api/tenant/portfolio`, {
    headers: getAuthHeaders(),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function listAudits(): Promise<AuditListResponse> {
  const res = await fetch(`${API_BASE_URL}/api/audits`, {
    headers: getAuthHeaders(),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function uploadAuditBatch(params: {
  files: File[];
  companyName: string;
  cnpj: string;
  rbt12Cents: number;
  alreadySegregatedPisCofins: boolean;
  alreadySegregatedIcmsSt: boolean;
}): Promise<CreateAuditUploadResponse> {
  const form = new FormData();
  for (const file of params.files) {
    form.append("files", file);
  }
  form.append("company_name", params.companyName);
  form.append("cnpj", params.cnpj);
  form.append("rbt12_cents", String(params.rbt12Cents));
  form.append(
    "already_segregated_pis_cofins",
    String(params.alreadySegregatedPisCofins)
  );
  form.append(
    "already_segregated_icms_st",
    String(params.alreadySegregatedIcmsSt)
  );

  const res = await fetch(`${API_BASE_URL}/api/audits/upload`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: form,
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function runSampleAudit(
  sampleSlug: "drogaria" | "autopecas" | "bebidas",
  params?: {
    rbt12Cents?: number;
    alreadySegregatedPisCofins?: boolean;
    alreadySegregatedIcmsSt?: boolean;
  }
): Promise<CreateAuditUploadResponse> {
  const body: Record<string, unknown> = {};
  if (params?.rbt12Cents && params.rbt12Cents > 0) {
    body.rbt12_cents = params.rbt12Cents;
  }
  if (typeof params?.alreadySegregatedPisCofins === "boolean") {
    body.already_segregated_pis_cofins = params.alreadySegregatedPisCofins;
  }
  if (typeof params?.alreadySegregatedIcmsSt === "boolean") {
    body.already_segregated_icms_st = params.alreadySegregatedIcmsSt;
  }
  const res = await fetch(
    `${API_BASE_URL}/api/audits/run-sample/${encodeURIComponent(sampleSlug)}`,
    {
      method: "POST",
      headers: getAuthHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function getPublicAudit(
  token: string
): Promise<PublicAuditResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}`,
    {
      headers: getAuthHeaders(),
      cache: "no-store",
    }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function createPixCheckout(
  token: string,
  provider: "MERCADOPAGO" = "MERCADOPAGO",
  payerEmail?: string
): Promise<CheckoutPixResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}/checkout`,
    {
      method: "POST",
      headers: getAuthHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        provider,
        ...(payerEmail?.trim() ? { payer_email: payerEmail.trim() } : {}),
      }),
    }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function createCardCheckout(
  token: string,
  payerEmail?: string
): Promise<CheckoutCardResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}/checkout-card`,
    {
      method: "POST",
      headers: getAuthHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        ...(payerEmail?.trim() ? { payer_email: payerEmail.trim() } : {}),
      }),
    }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function simulatePixConfirmation(
  token: string
): Promise<{
  public_token: string;
  is_unlocked: boolean;
  payment_status: string;
  unlock_channel: string;
  unlocked_at: string;
}> {
  const res = await fetch(
    `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}/simulate-pix`,
    {
      method: "POST",
      headers: getAuthHeaders(),
    }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function updateAuditWhiteLabel(
  token: string,
  params: { firm_name: string; firm_cnpj: string }
): Promise<{
  public_token: string;
  white_label_firm_name: string;
  white_label_firm_cnpj: string;
}> {
  const res = await fetch(
    `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}/white-label`,
    {
      method: "PUT",
      headers: getAuthHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(params),
    }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export async function searchNcm(query: string): Promise<NcmSearchResponse> {
  const res = await fetch(
    `${API_BASE_URL}/api/tools/ncm-search?q=${encodeURIComponent(query)}`,
    { cache: "no-store" }
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return res.json();
}

export function getExportXlsxUrl(token: string): string {
  return `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}/export-xlsx`;
}

export function getExportPdfUrl(
  token: string,
  firmName?: string,
  firmCnpj?: string
): string {
  const base = `${API_BASE_URL}/api/public/audits/${encodeURIComponent(token)}/export-pdf`;
  const qs = new URLSearchParams();
  if (firmName && firmName.trim()) qs.set("firm_name", firmName.trim());
  if (firmCnpj && firmCnpj.trim()) qs.set("firm_cnpj", firmCnpj.trim());
  const q = qs.toString();
  return q ? `${base}?${q}` : base;
}

export async function downloadProtectedFile(
  url: string,
  fallbackFilename: string
): Promise<void> {
  const res = await fetch(url, { headers: getAuthHeaders() });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  const cd = res.headers.get("Content-Disposition") || "";
  const match = cd.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] || fallbackFilename;
  const blob = await res.blob();
  const objUrl = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(objUrl);
}
