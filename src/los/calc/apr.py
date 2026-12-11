"""The annual percentage rate (specification requirement 050).

Method: Regulation Z Appendix J, actuarial method, for regular unit periods. The APR is the periodic rate
times the periods in a year.

This module does not cover: an odd first period, odd last payment, irregular periods or several advances.
See `docs/spec/issues/c01-calc-apr-scope.md`.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from los.calc.cashflow import internal_rate
from los.spec import implements


def amount_financed(principal: Decimal, prepaid_finance_charges: Decimal) -> Decimal:
    """Return the principal less the prepaid finance charges."""
    return principal - prepaid_finance_charges


@implements("050")
def apr(amount_financed: Decimal, payments: Sequence[Decimal], payments_per_year: int = 12) -> Decimal:
    """Return the APR as a percent with 3 places.

    One advance at the start and regular unit periods only. Odd first periods and
    multiple advances are not covered.
    """
    return internal_rate(amount_financed, payments, payments_per_year)


@implements("050")
def appendix_j_rate(advances, payments, periods_per_year: Decimal, bracket: tuple[Decimal, Decimal]) -> Decimal:
    """Solve the Appendix J equation on an explicit bracket; return unrounded annual percent.

    Each flow is (positive amount, whole unit periods, fractional unit period).
    A bracket identifies a root, but does not establish that it is unique.
    """
    from decimal import localcontext

    if not advances or not payments or periods_per_year <= 0:
        raise ValueError("positive advances, payments and periods per year are required")
    for amount, periods, fraction in [*advances, *payments]:
        if amount <= 0 or not isinstance(periods, int) or periods < 0 or not 0 <= fraction < 1:
            raise ValueError("invalid Appendix J flow")
    low, high = bracket
    if low <= -1 or low >= high:
        raise ValueError("invalid rate bracket")
    with localcontext() as ctx:
        ctx.prec = 60

        def balance(rate):
            def pv(flows):
                return sum(
                    amount / ((1 + fraction * rate) * (1 + rate) ** periods) for amount, periods, fraction in flows
                )

            return pv(advances) - pv(payments)

        left, right = balance(low), balance(high)
        if left == 0:
            return low * periods_per_year * 100
        if right == 0:
            return high * periods_per_year * 100
        if (left > 0) == (right > 0):
            raise ValueError("rate bracket does not contain a root")
        for _ in range(200):
            mid = (low + high) / 2
            value = balance(mid)
            if (value > 0) == (left > 0):
                low, left = mid, value
            else:
                high = mid
        return (low + high) / 2 * periods_per_year * 100


def apr_within_general_tolerance(disclosed: Decimal, actual: Decimal, *, irregular: bool) -> bool:
    """Check the general tolerance only; mortgage-specific rules need separate assessment."""
    if not isinstance(irregular, bool):
        raise ValueError("transaction classification is required")
    return abs(disclosed - actual) <= (Decimal("0.25") if irregular else Decimal("0.125"))


def appendix_j_interval(start, end, kind: str, size: int = 1, *, end_of_month: bool = False) -> tuple[int, Decimal]:
    """Measure an interval in a specified Appendix J unit period."""
    from calendar import monthrange
    from datetime import date

    if end < start or size <= 0:
        raise ValueError("invalid interval")
    if kind in ("day", "week"):
        length = size * (7 if kind == "week" else 1)
        whole, remainder = divmod((end - start).days, length)
        return whole, Decimal(remainder) / length
    if kind not in ("month", "semimonth") or (kind == "semimonth" and size != 1) or size > 11:
        raise ValueError("unsupported unit period")
    months = (end.year - start.year) * 12 + end.month - start.month

    def back(n):
        index = end.year * 12 + end.month - 1 - n
        year, month0 = divmod(index, 12)
        last = monthrange(year, month0 + 1)[1]
        day = last if end_of_month else min(end.day, last)
        return date(year, month0 + 1, day)

    if back(months) < start:
        months -= 1
    remainder = (back(months) - start).days
    days = months * 30 + remainder
    length = 15 if kind == "semimonth" else size * 30
    whole, odd = divmod(days, length)
    return whole, Decimal(odd) / length
