"""The effective interest rate under 12 CFR 617.7125 (specification requirement 093)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from fractions import Fraction

from los.calc.cashflow import CENT, internal_rate
from los.spec import implements

ALLOCATION_METHOD = "pro_rata_by_principal"


@implements("093")
def effective_interest_rate(
    principal: Decimal,
    payments: Sequence[Decimal],
    stock_amount: Decimal,
    origination_charges: Decimal,
    stock_retired_at_end: bool = True,
    payments_per_year: int = 12,
) -> Decimal:
    """Return the effective interest rate as a percent with 3 places.

    The borrower receives the principal less the stock bought and the origination charges. The borrower pays
    the payments. This demo assumes the stock is redeemed with the last payment when `stock_retired_at_end` is true;
    redemption is a borrower inflow and is not guaranteed.
    """
    net = principal - stock_amount - origination_charges
    flows = list(payments)
    if stock_retired_at_end and flows:
        flows[-1] = flows[-1] - stock_amount
    return internal_rate(net, flows, payments_per_year)


def allocate(total: Decimal, weights: Sequence[Decimal]) -> list[Decimal]:
    """Share `total` among loans in proportion to the weights (the principals). The shares add up to `total`.

    Method `pro_rata_by_principal`. Round each share down to whole cents first. Assign the remaining cents
    to the largest fractional remainders, in input order for equal remainders.
    """
    exact_weights = [Fraction(weight) for weight in weights]
    weight_sum = sum(exact_weights)
    if weight_sum <= 0 or any(weight < 0 for weight in exact_weights):
        raise ValueError("the weights must be nonnegative and at least one must be positive")
    cents = Fraction(total) / Fraction(CENT)
    if cents.denominator != 1:
        raise ValueError("the amount must be a whole number of cents")
    exact = [abs(cents) * weight / weight_sum for weight in exact_weights]
    shares = [int(part) for part in exact]
    order = sorted(range(len(shares)), key=lambda i: exact[i] - shares[i], reverse=True)
    for i in order[: int(abs(cents)) - sum(shares)]:
        shares[i] += 1
    sign = -1 if cents < 0 else 1
    return [CENT * (sign * share) for share in shares]
