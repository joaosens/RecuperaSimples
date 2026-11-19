/** Formatadores determinísticos (centavos -> BRL, bps -> %, NCM, CNPJ) e preview Anexo I. */

export interface Anexo1BracketPreview {
  rbt12Cents: number;
  bracket: number;
  nominalRateBps: number;
  deductionCents: number;
  effectiveRateBps: number;
  effectiveRatePercent: string;
  pisShareBps: number;
  cofinsShareBps: number;
  icmsShareBps: number;
  sublimiteIcmsOutsideDas: boolean;
}

/**
 * Converte centavos inteiros para string BRL (R$ 1.234,56) sem usar ponto flutuante
 * na aritmética monetária.
 */
export function formatCentsToBrl(cents: number): string {
  const safeCents = Math.trunc(Number.isFinite(cents) ? cents : 0);
  const sign = safeCents < 0 ? "-" : "";
  const absCents = Math.abs(safeCents);
  const reais = Math.floor(absCents / 100);
  const centavos = absCents % 100;
  const reaisGrouped = reais.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const centavosStr = centavos.toString().padStart(2, "0");
  return `${sign}R$ ${reaisGrouped},${centavosStr}`;
}

export function formatBpsToPercent(bps: number, decimals: number = 2): string {
  const safeBps = Math.trunc(Number.isFinite(bps) ? bps : 0);
  const sign = safeBps < 0 ? "-" : "";
  const absBps = Math.abs(safeBps);
  const integerPart = Math.floor(absBps / 100);
  const remainder = absBps % 100;
  if (decimals === 0) {
    return `${sign}${integerPart}%`;
  }
  return `${sign}${integerPart},${remainder.toString().padStart(2, "0")}%`;
}

export function formatNcm(ncm: string): string {
  if (!ncm) return "0000.00.00";
  if (ncm.includes("*")) return "****.**.**";
  const digits = ncm.replace(/\D/g, "");
  if (digits.length === 8) {
    return `${digits.slice(0, 4)}.${digits.slice(4, 6)}.${digits.slice(6, 8)}`;
  }
  if (digits.length === 6) {
    return `${digits.slice(0, 4)}.${digits.slice(4, 6)}`;
  }
  return ncm;
}

export function formatCnpj(cnpj: string): string {
  const digits = (cnpj || "").replace(/\D/g, "").padStart(14, "0").slice(0, 14);
  return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8, 12)}-${digits.slice(12, 14)}`;
}

export function formatCompetency(comp: string): string {
  if (!comp || !comp.includes("-")) return comp;
  const [year, month] = comp.split("-");
  return `${month}/${year}`;
}

/**
 * Converte input humano (ex: "1200000,00" ou "1.200.000") para centavos inteiros.
 */
export function parseBrlInputToCents(raw: string): number {
  const trimmed = (raw || "").trim();
  if (!trimmed) return 0;

  const cleaned = trimmed.replace(/[R$\s]/g, "");
  if (cleaned.includes(",")) {
    const parts = cleaned.split(",");
    const reaisDigits = parts[0].replace(/\D/g, "") || "0";
    const centDigits = (parts[1] || "").replace(/\D/g, "").padEnd(2, "0").slice(0, 2);
    return Number.parseInt(reaisDigits, 10) * 100 + Number.parseInt(centDigits, 10);
  }
  if (/^\d+\.\d{1,2}$/.test(cleaned)) {
    const [reaisStr, centsStr] = cleaned.split(".");
    return Number.parseInt(reaisStr, 10) * 100 + Number.parseInt(centsStr.padEnd(2, "0"), 10);
  }
  const reaisOnly = cleaned.replace(/\D/g, "");
  if (!reaisOnly) return 0;
  return Number.parseInt(reaisOnly, 10) * 100;
}

/**
 * Preview instantâneo da tabela oficial do Anexo I (LC 123/2006) em centavos/BigInt
 * para feedback em tempo real no simulador RBT12 da Home (zero float).
 */
export function calculateAnexo1Preview(rbt12Cents: number): Anexo1BracketPreview {
  const safeRbt = Math.max(1, Math.min(480_000_000, Math.trunc(rbt12Cents || 1)));

  const brackets = [
    { bracket: 1, min: 1, max: 18_000_000, nomBps: 400, dedCents: 0, icmsBps: 3400, cofinsBps: 1274, pisBps: 276 },
    { bracket: 2, min: 18_000_001, max: 36_000_000, nomBps: 730, dedCents: 594_000, icmsBps: 3400, cofinsBps: 1274, pisBps: 276 },
    { bracket: 3, min: 36_000_001, max: 72_000_000, nomBps: 950, dedCents: 1_386_000, icmsBps: 3350, cofinsBps: 1274, pisBps: 276 },
    { bracket: 4, min: 72_000_001, max: 180_000_000, nomBps: 1070, dedCents: 2_250_000, icmsBps: 3350, cofinsBps: 1274, pisBps: 276 },
    { bracket: 5, min: 180_000_001, max: 360_000_000, nomBps: 1430, dedCents: 8_730_000, icmsBps: 3350, cofinsBps: 1274, pisBps: 276 },
    { bracket: 6, min: 360_000_001, max: 480_000_000, nomBps: 1900, dedCents: 37_800_000, icmsBps: 0, cofinsBps: 2827, pisBps: 613 },
  ];

  const found = brackets.find((b) => safeRbt >= b.min && safeRbt <= b.max) ?? brackets[0];

  let effectiveBps = found.nomBps;
  let effectiveStr = `${Math.floor(found.nomBps / 100)},${(found.nomBps % 100).toString().padStart(2, "0")}00%`;

  if (found.bracket > 1) {
    const rbtBig = BigInt(safeRbt);
    const nomBpsBig = BigInt(found.nomBps);
    const dedBig = BigInt(found.dedCents);
    const numerator = rbtBig * nomBpsBig * BigInt(100) - dedBig * BigInt(1_000_000);
    const effMillionths = (numerator + rbtBig / BigInt(2)) / rbtBig;
    effectiveBps = Number((effMillionths + BigInt(50)) / BigInt(100));
    const intPart = effMillionths / BigInt(10000);
    const fracPart = (effMillionths % BigInt(10000)).toString().padStart(4, "0");
    effectiveStr = `${intPart.toString()},${fracPart}%`;
  }

  return {
    rbt12Cents: safeRbt,
    bracket: found.bracket,
    nominalRateBps: found.nomBps,
    deductionCents: found.dedCents,
    effectiveRateBps: effectiveBps,
    effectiveRatePercent: effectiveStr,
    pisShareBps: found.pisBps,
    cofinsShareBps: found.cofinsBps,
    icmsShareBps: found.icmsBps,
    sublimiteIcmsOutsideDas: found.bracket === 6,
  };
}
