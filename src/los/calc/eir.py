"""The effective interest rate under 12 CFR 617.7125 (specification requirement 093)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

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
    the payments. The borrower gets the stock back with the last payment when `stock_retired_at_end` is true.
    """
    net = principal - stock_amount - origination_charges
    flows = list(payments)
    if stock_retired_at_end and flows:
        flows[-1] = flows[-1] + stock_amount
    return internal_rate(net, flows, payments_per_year)


def allocate(total: Decimal, weights: Sequence[Decimal]) -> list[Decimal]:
    """Share `total` among loans in proportion to the weights (the principals). The shares add up to `total`.

    Method `pro_rata_by_principal`. Each share has 2 places. The rounding remainder goes to the largest weight.
    """
    weight_sum = sum(weights, Decimal(0))
    if not weights or weight_sum <= 0:
        raise ValueError("the weights must be positive")
    shares = [(total * w / weight_sum).quantize(CENT, ROUND_HALF_UP) for w in weights]
    shares[list(weights).index(max(weights))] += total - sum(shares, Decimal(0))
    return shares
