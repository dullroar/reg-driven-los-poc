"""Scratch-only regular closed-end MAPR threshold arithmetic; no legal coverage decision."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


@dataclass(frozen=True)
class Charge:
    amount: Decimal
    classification: str
    source: str


@dataclass(frozen=True)
class Assessment:
    status: str
    reason: str = ""


def _money(value):
    return (
        isinstance(value, Decimal) and value.is_finite() and value.as_tuple().exponent >= -6 and value.adjusted() <= 15
    )


def assess_mapr(
    *,
    amount_advanced,
    payments,
    charges,
    schedule_verified,
    periods_per_year=12,
    charges_complete=False,
    maximum_percent=Decimal("36"),
):
    """Compare a supported schedule exactly; caller must authenticate all inputs and charge classifications.

    One time-zero advance, monthly equal full periods, strictly positive payments, prepaid
    included charges only. Excluded charges require documented classification. No APR
    display value is reused. This helper does not establish borrower coverage or disclosure.
    """
    review = Assessment("review", "Unsupported or incomplete schedule or charge evidence.")
    if (
        schedule_verified is not True
        or charges_complete is not True
        or type(periods_per_year) is not int
        or periods_per_year != 12
        or not isinstance(maximum_percent, Decimal)
        or not maximum_percent.is_finite()
        or maximum_percent < 0
    ):
        return review
    if (
        not _money(amount_advanced)
        or amount_advanced <= 0
        or not isinstance(payments, (tuple, list))
        or not 1 <= len(payments) <= 600
    ):
        return review
    if any(not _money(p) or p <= 0 for p in payments) or not isinstance(charges, (tuple, list)) or len(charges) > 100:
        return review
    if any(
        not isinstance(c, Charge)
        or not _money(c.amount)
        or c.amount < 0
        or c.classification not in ("included_prepaid", "excluded")
        or not isinstance(c.source, str)
        or not c.source.strip()
        for c in charges
    ):
        return review
    advance = Fraction(amount_advanced) - sum(
        (Fraction(c.amount) for c in charges if c.classification == "included_prepaid"), Fraction()
    )
    if advance <= 0:
        return review
    values = [Fraction(p) for p in payments]

    def pv(rate):
        return sum((p / rate**n for n, p in enumerate(values, 1)), Fraction())

    if pv(Fraction(1, 2)) < advance or pv(Fraction(11)) > advance:
        return Assessment("review", "The supported rate bracket does not contain a root.")
    residual = pv(Fraction(1) + Fraction(maximum_percent) / 1200) - advance
    return Assessment("above" if residual > 0 else "below" if residual < 0 else "at_limit")
