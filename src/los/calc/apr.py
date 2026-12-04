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
