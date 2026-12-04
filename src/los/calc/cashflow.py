"""Cash-flow helpers: the payment schedule and the internal rate. Decimal only."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal, localcontext

from los.spec import implements

CENT = Decimal("0.01")
_PRECISION = 60


def _periods(months: int, payments_per_year: int) -> int:
    if months <= 0 or payments_per_year <= 0 or (months * payments_per_year) % 12 != 0:
        raise ValueError("the term must be a positive whole number of payment periods")
    return months * payments_per_year // 12


@implements("186")
def payment_schedule(
    principal: Decimal,
    annual_rate_pct: Decimal,
    term_months: int,
    amortization_months: int | None = None,
    payments_per_year: int = 12,
) -> list[Decimal]:
    """Return the payments, rounded to cents, one for each period of the term.

    The level payment amortizes the principal over `amortization_months` (default: the term).
    When the amortization is longer than the term, the last payment has the balloon.
    When they are equal, the last payment clears the balance.
    """
    count = _periods(term_months, payments_per_year)
    amort = _periods(amortization_months or term_months, payments_per_year)
    if amort < count:
        raise ValueError("the amortization cannot be shorter than the term")
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        rate = annual_rate_pct / Decimal(100) / Decimal(payments_per_year)
        if rate == 0:
            level = (principal / amort).quantize(CENT, ROUND_HALF_UP)
        else:
            level = (principal * rate / (1 - (1 + rate) ** -amort)).quantize(CENT, ROUND_HALF_UP)
        payments: list[Decimal] = []
        balance = principal
        for number in range(1, count + 1):
            interest = (balance * rate).quantize(CENT, ROUND_HALF_UP)
            if number == count:
                payments.append(balance + interest)
            else:
                payments.append(level)
                balance = balance + interest - level
        return payments


def _present_value(rate: Decimal, payments: Sequence[Decimal]) -> Decimal:
    factor = 1 + rate
    total = Decimal(0)
    discount = Decimal(1)
    for payment in payments:
        discount = discount / factor
        total += payment * discount
    return total


def present_value(annual_rate_pct: Decimal, payments: Sequence[Decimal], periods_per_year: int) -> Decimal:
    """Discount the payments (periods 1, 2, ...) at an annual percent rate."""
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        return _present_value(annual_rate_pct / Decimal(100) / Decimal(periods_per_year), payments)


def internal_rate(advances: Decimal, payments: Sequence[Decimal], periods_per_year: int) -> Decimal:
    """Return the annual percent rate (3 places) at which the payments have a present value equal to `advances`.

    The advance is at period 0. The payments are at periods 1, 2, ... The method is bisection.
    """
    if advances <= 0 or not payments or periods_per_year <= 0:
        raise ValueError("the advances and the payments must be positive")
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        low, high = Decimal("-0.5"), Decimal(10)
        if _present_value(low, payments) < advances or _present_value(high, payments) > advances:
            raise ValueError("no rate makes the payments equal to the advances")
        for _ in range(200):
            mid = (low + high) / 2
            if _present_value(mid, payments) > advances:
                low = mid
            else:
                high = mid
        return (((low + high) / 2) * periods_per_year * 100).quantize(Decimal("0.001"), ROUND_HALF_UP)
