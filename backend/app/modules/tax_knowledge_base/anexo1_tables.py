"""Tabela oficial do Anexo I da LC 123/2006 (Comércio) e cálculo da alíquota efetiva."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext

MAX_RBT12_CENTS = 480_000_000
FIRST_BRACKET_MAX_CENTS = 18_000_000
FIFTH_BRACKET_MAX_CENTS = 360_000_000


@dataclass(frozen=True)
class Anexo1Bracket:
    """Faixa oficial do Anexo I (Comércio) da LC 123/2006."""

    bracket: int
    min_cents: int
    max_cents: int
    nominal_rate: Decimal
    deduction_cents: int
    icms_share: Decimal
    cofins_share: Decimal
    pis_share: Decimal


ANEXO_1_BRACKETS: tuple[Anexo1Bracket, ...] = (
    Anexo1Bracket(
        bracket=1,
        min_cents=1,
        max_cents=18_000_000,
        nominal_rate=Decimal("0.04"),
        deduction_cents=0,
        icms_share=Decimal("0.34"),
        cofins_share=Decimal("0.1274"),
        pis_share=Decimal("0.0276"),
    ),
    Anexo1Bracket(
        bracket=2,
        min_cents=18_000_001,
        max_cents=36_000_000,
        nominal_rate=Decimal("0.073"),
        deduction_cents=594_000,
        icms_share=Decimal("0.34"),
        cofins_share=Decimal("0.1274"),
        pis_share=Decimal("0.0276"),
    ),
    Anexo1Bracket(
        bracket=3,
        min_cents=36_000_001,
        max_cents=72_000_000,
        nominal_rate=Decimal("0.095"),
        deduction_cents=1_386_000,
        icms_share=Decimal("0.335"),
        cofins_share=Decimal("0.1274"),
        pis_share=Decimal("0.0276"),
    ),
    Anexo1Bracket(
        bracket=4,
        min_cents=72_000_001,
        max_cents=180_000_000,
        nominal_rate=Decimal("0.107"),
        deduction_cents=2_250_000,
        icms_share=Decimal("0.335"),
        cofins_share=Decimal("0.1274"),
        pis_share=Decimal("0.0276"),
    ),
    Anexo1Bracket(
        bracket=5,
        min_cents=180_000_001,
        max_cents=360_000_000,
        nominal_rate=Decimal("0.143"),
        deduction_cents=8_730_000,
        icms_share=Decimal("0.335"),
        cofins_share=Decimal("0.1274"),
        pis_share=Decimal("0.0276"),
    ),
    Anexo1Bracket(
        bracket=6,
        min_cents=360_000_001,
        max_cents=480_000_000,
        nominal_rate=Decimal("0.19"),
        deduction_cents=37_800_000,
        icms_share=Decimal("0"),
        cofins_share=Decimal("0.2827"),
        pis_share=Decimal("0.0613"),
    ),
)


@dataclass(frozen=True)
class EffectiveRateResult:
    """Resultado completo do enquadramento e alíquota efetiva no Anexo I."""

    rbt12_cents: int
    bracket: int
    nominal_rate: Decimal
    deduction_cents: int
    effective_rate: Decimal
    pis_share: Decimal
    cofins_share: Decimal
    icms_share: Decimal
    tau_pis: Decimal
    tau_cofins: Decimal
    tau_icms: Decimal
    effective_rate_bps: int
    nominal_rate_bps: int
    pis_share_bps: int
    cofins_share_bps: int
    icms_share_bps: int
    effective_rate_percent_str: str
    sublimite_icms_outside_das: bool


def _to_bps(rate: Decimal) -> int:
    """Convert decimal rate (e.g. 0.08825) to basis points (883)."""
    with localcontext() as ctx:
        ctx.prec = 28
        return int((rate * Decimal("10000")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _format_percent(rate: Decimal) -> str:
    """Format a decimal rate (e.g. 0.04) with 4 decimal places."""
    with localcontext() as ctx:
        ctx.prec = 28
        pct = (rate * Decimal("100")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        return f"{pct}%"


def find_anexo1_bracket(rbt12_cents: int) -> Anexo1Bracket:
    """Locate the Anexo I bracket for the given 12-month gross revenue in cents."""
    if not isinstance(rbt12_cents, int) or isinstance(rbt12_cents, bool):
        raise ValueError("rbt12_cents deve ser um inteiro em centavos.")
    if rbt12_cents <= 0 or rbt12_cents > MAX_RBT12_CENTS:
        raise ValueError(
            f"RBT12 fora do limite do Simples Nacional (1 a {MAX_RBT12_CENTS} centavos): {rbt12_cents}"
        )
    for item in ANEXO_1_BRACKETS:
        if item.min_cents <= rbt12_cents <= item.max_cents:
            return item
    raise ValueError(f"Faixa do Anexo I não encontrada para RBT12={rbt12_cents}")


def calculate_anexo1_effective_rates(rbt12_cents: int) -> EffectiveRateResult:
    """Calculate exact Decimal effective rate and PIS/COFINS/ICMS partitions for Anexo I."""
    bracket = find_anexo1_bracket(rbt12_cents)

    with localcontext() as ctx:
        ctx.prec = 28
        if rbt12_cents <= FIRST_BRACKET_MAX_CENTS:
            effective_rate = Decimal("0.04")
        else:
            rbt_dec = Decimal(rbt12_cents)
            ded_dec = Decimal(bracket.deduction_cents)
            effective_rate = ((rbt_dec * bracket.nominal_rate) - ded_dec) / rbt_dec

        tau_pis = effective_rate * bracket.pis_share
        tau_cofins = effective_rate * bracket.cofins_share
        tau_icms = effective_rate * bracket.icms_share

    return EffectiveRateResult(
        rbt12_cents=rbt12_cents,
        bracket=bracket.bracket,
        nominal_rate=bracket.nominal_rate,
        deduction_cents=bracket.deduction_cents,
        effective_rate=effective_rate,
        pis_share=bracket.pis_share,
        cofins_share=bracket.cofins_share,
        icms_share=bracket.icms_share,
        tau_pis=tau_pis,
        tau_cofins=tau_cofins,
        tau_icms=tau_icms,
        effective_rate_bps=_to_bps(effective_rate),
        nominal_rate_bps=_to_bps(bracket.nominal_rate),
        pis_share_bps=_to_bps(bracket.pis_share),
        cofins_share_bps=_to_bps(bracket.cofins_share),
        icms_share_bps=_to_bps(bracket.icms_share),
        effective_rate_percent_str=_format_percent(effective_rate),
        sublimite_icms_outside_das=bracket.bracket == 6,
    )
