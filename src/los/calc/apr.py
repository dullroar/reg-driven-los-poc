"""Annual percentage rates under Regulation Z Appendix J.

The legacy ``apr`` entry point handles one advance and regular periods. Dated
schedules use the explicit Appendix J equation and supported calendar units.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal, localcontext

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
    with localcontext() as ctx:
        ctx.prec = max(60, len(disclosed.as_tuple().digits), len(actual.as_tuple().digits)) + 3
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
        is_month_end = end.day == monthrange(end.year, end.month)[1]
        day = last if end_of_month and is_month_end else min(end.day, last)
        return date(year, month0 + 1, day)

    if back(months) < start:
        months -= 1
    remainder = (back(months) - start).days
    days = months * 30 + remainder
    length = 15 if kind == "semimonth" else size * 30
    whole, odd = divmod(days, length)
    return whole, Decimal(odd) / length


def select_appendix_j_unit(start, advance_dates, payment_dates):
    """Select a provable repeated month or week unit; ambiguous cases need review."""
    from calendar import monthrange
    from collections import Counter

    if not advance_dates or not payment_dates:
        raise ValueError("unit requires dated flows")
    intervals = []
    for dates in (advance_dates, payment_dates):
        intervals.extend(zip(dates, dates[1:], strict=False))
    after_start = [d for d in [*advance_dates, *payment_dates] if d > start]
    if after_start:
        first = (start, min(after_start))
        if first not in intervals:
            intervals.append(first)
    definite = Counter()
    possible = Counter()
    unsupported = Counter()
    for earlier, later in intervals:
        days = (later - earlier).days
        if days <= 0:
            raise ValueError("invalid unit interval")
        options = []
        months = (later.year - earlier.year) * 12 + later.month - earlier.month
        both_last = (
            earlier.day == monthrange(earlier.year, earlier.month)[1]
            and later.day == monthrange(later.year, later.month)[1]
        )
        feb_clamp = later.month == 2 and later.day == monthrange(later.year, 2)[1] and earlier.day in (29, 30)
        if 1 <= months <= 11 and (earlier.day == later.day or both_last or feb_clamp):
            options.append(("month", months))
        if days % 7 == 0 and days <= 364:
            options.append(("week", days // 7))
        if len(options) == 1:
            definite[options[0]] += 1
        if not options:
            unsupported[days] += 1
        possible.update(options)

    def length(unit):
        return Decimal(unit[1]) * (Decimal(365) / 12 if unit[0] == "month" else 7)

    for unit in sorted(possible, key=lambda u: (-definite[u], length(u))):
        count = definite[unit]
        if count < 2:
            continue
        if any(
            n > count or (n == count and length(other) < length(unit)) for other, n in possible.items() if other != unit
        ):
            continue
        if any(n >= count for n in unsupported.values()):
            continue
        return unit
    raise ValueError("unit period needs review")


@implements("050")
def dated_apr(start, advances, payments):
    """Calculate supported dated cash flows with a unique nonnegative root."""
    if not advances or not payments:
        raise ValueError("unsupported schedule")
    dates = [d for d, _ in advances]
    pay_dates = [d for d, _ in payments]
    if dates != sorted(dates) or pay_dates != sorted(pay_dates) or start > dates[0] or dates[-1] >= pay_dates[0]:
        raise ValueError("unsupported chronology")
    if any(amount <= 0 for _, amount in [*advances, *payments]):
        raise ValueError("amounts must be positive")
    from calendar import monthrange

    kind, size = select_appendix_j_unit(start, dates, pay_dates)
    end_of_month = kind == "month" and all(d.day == monthrange(d.year, d.month)[1] for d in pay_dates)
    periods_per_year = Decimal(12 if kind == "month" else 52) / size
    advance_flows = [
        (amount, *appendix_j_interval(start, d, kind, size, end_of_month=end_of_month)) for d, amount in advances
    ]
    payment_flows = [
        (amount, *appendix_j_interval(start, d, kind, size, end_of_month=end_of_month)) for d, amount in payments
    ]
    # Strictly separated positions make the payment/advance PV ratio decrease.
    if max((t, f) for _, t, f in advance_flows) >= min((t, f) for _, t, f in payment_flows):
        raise ValueError("unsupported chronology")
    return appendix_j_rate(advance_flows, payment_flows, periods_per_year, (Decimal(0), Decimal(10)))


def dated_monthly_apr(start, advances, payments):
    """Compatibility name for the dated actuarial calculator."""
    return dated_apr(start, advances, payments)
