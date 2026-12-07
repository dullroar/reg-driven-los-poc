"""Loan-to-value ratios. Decimal only."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

_PLACES = Decimal("0.0001")


def _ratio(amount: Decimal, value: Decimal) -> Decimal:
    if value <= 0:
        raise ValueError("the value must be positive")
    return (amount / value).quantize(_PLACES, ROUND_HALF_UP)


def ltv(loan_amount: Decimal, prior_lien_balances: Sequence[Decimal], value: Decimal) -> Decimal:
    """Return (loan amount + prior liens) / value, with 4 places (a ratio: 0.8000 is 80 percent)."""
    return _ratio(loan_amount + sum(prior_lien_balances, Decimal(0)), value)


def combined_ltv(
    loan_amount: Decimal,
    prior_lien_balances: Sequence[Decimal],
    other_loan_amounts: Sequence[Decimal],
    value: Decimal,
) -> Decimal:
    """Return the combined ratio: this loan, prior liens and the other loans on the same collateral."""
    return _ratio(
        loan_amount + sum(prior_lien_balances, Decimal(0)) + sum(other_loan_amounts, Decimal(0)),
        value,
    )
