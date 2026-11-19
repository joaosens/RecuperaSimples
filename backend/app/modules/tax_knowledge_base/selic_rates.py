"""Índices mensais da Taxa SELIC e cálculo de atualização para restituição do DAS."""

from __future__ import annotations

from decimal import Decimal, localcontext

# Taxas SELIC mensais expressas em basis points (100 bps = 1,00% ao mês).
# Regra Receita Federal para restituição: soma das taxas SELIC mensais a partir
# do mês seguinte ao pagamento do DAS (que vence no mês subsequente à competência)
# até o mês anterior à restituição, acrescida de 1,00% (100 bps) no mês do pedido.
MONTHLY_SELIC_BPS: dict[str, int] = {
    "2021-01": 15, "2021-02": 13, "2021-03": 20, "2021-04": 21,
    "2021-05": 27, "2021-06": 31, "2021-07": 36, "2021-08": 43,
    "2021-09": 44, "2021-10": 49, "2021-11": 59, "2021-12": 77,
    "2022-01": 73, "2022-02": 76, "2022-03": 93, "2022-04": 83,
    "2022-05": 103, "2022-06": 102, "2022-07": 103, "2022-08": 117,
    "2022-09": 107, "2022-10": 102, "2022-11": 102, "2022-12": 112,
    "2023-01": 112, "2023-02": 92, "2023-03": 117, "2023-04": 92,
    "2023-05": 112, "2023-06": 107, "2023-07": 107, "2023-08": 114,
    "2023-09": 97, "2023-10": 100, "2023-11": 92, "2023-12": 89,
    "2024-01": 97, "2024-02": 80, "2024-03": 83, "2024-04": 89,
    "2024-05": 83, "2024-06": 79, "2024-07": 91, "2024-08": 87,
    "2024-09": 84, "2024-10": 93, "2024-11": 79, "2024-12": 93,
    "2025-01": 101, "2025-02": 99, "2025-03": 96, "2025-04": 106,
    "2025-05": 114, "2025-06": 110, "2025-07": 122, "2025-08": 116,
    "2025-09": 122, "2025-10": 122, "2025-11": 105, "2025-12": 122,
    "2026-01": 118, "2026-02": 102, "2026-03": 118, "2026-04": 112,
    "2026-05": 115, "2026-06": 110, "2026-07": 115, "2026-08": 112,
    "2026-09": 108, "2026-10": 110, "2026-11": 100, "2026-12": 100,
}

DEFAULT_FALLBACK_MONTHLY_BPS = 100


def _add_months(competency: str, delta: int) -> str:
    year_str, month_str = competency.split("-")
    year = int(year_str)
    month = int(month_str)
    total_months = year * 12 + (month - 1) + delta
    new_year, new_month_idx = divmod(total_months, 12)
    return f"{new_year:04d}-{new_month_idx + 1:02d}"


def calculate_selic_factor(
    competency: str,
    reference_competency: str = "2026-11",
) -> Decimal:
    """Compute simple accumulated SELIC factor (e.g. Decimal('0.1354') = 13.54%) for a competency."""
    if not competency or len(competency) != 7 or competency[4] != "-":
        return Decimal("0")

    # O DAS da competência m vence e é pago em m + 1.
    payment_month = _add_months(competency, 1)
    if payment_month >= reference_competency:
        return Decimal("0")

    total_bps = 0
    cursor = _add_months(payment_month, 1)
    while cursor < reference_competency:
        total_bps += MONTHLY_SELIC_BPS.get(cursor, DEFAULT_FALLBACK_MONTHLY_BPS)
        cursor = _add_months(cursor, 1)

    # Acréscimo legal de 1,00% no mês da restituição.
    total_bps += 100

    with localcontext() as ctx:
        ctx.prec = 28
        return Decimal(total_bps) / Decimal("10000")
