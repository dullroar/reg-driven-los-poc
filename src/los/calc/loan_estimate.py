"""Display calculations for Loan Estimate amounts under section 1026.37(o)(4)."""

from decimal import ROUND_HALF_UP, Decimal

from los.spec import implements


def _whole(amount: Decimal) -> Decimal:
    if not amount.is_finite() or amount < 0:
        raise ValueError("A nonnegative finite amount is required")
    return amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


@implements("N-08")
def cost_subtotal(amounts: list[Decimal]) -> Decimal:
    """Sum rounded nonnegative cost lines, without changing their source values."""
    return sum((_whole(amount) for amount in amounts), Decimal(0))


@implements("N-08")
def projected_total(principal_interest: Decimal, insurance: Decimal, escrow: Decimal) -> Decimal:
    """Add exact principal and interest to rounded insurance and escrow, then round."""
    if not principal_interest.is_finite() or principal_interest < 0:
        raise ValueError("A nonnegative finite principal and interest amount is required")
    return _whole(principal_interest + _whole(insurance) + _whole(escrow))


@implements("N-08")
def percent(value: Decimal) -> str:
    """Round a percentage to three places and remove trailing zeros."""
    if not value.is_finite():
        raise ValueError("A finite percentage is required")
    return format(value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP), "f").rstrip("0").rstrip(".")


@implements("N-08")
def purchase_cash_to_close(
    *,
    closing_costs: Decimal,
    loan_amount: Decimal,
    sale_price: Decimal,
    assumed_loans: Decimal,
    third_party_payments: Decimal,
    deposit: Decimal,
    seller_credits: Decimal,
    other_adjustments: Decimal,
) -> dict[str, Decimal]:
    """Calculate the standard table for a purchase with a nonnegative down payment.

    Third-party payments include the sale price but exclude closing costs. Other
    adjustments are signed. Refinance and purchase funds-to-borrower cases need
    separate treatment and are not accepted here.
    """
    values = (closing_costs, loan_amount, sale_price, assumed_loans, third_party_payments, deposit, seller_credits)
    if any(not x.is_finite() or x < 0 for x in values) or not other_adjustments.is_finite():
        raise ValueError("Enter finite nonnegative purchase amounts and a finite signed adjustment")
    down = sale_price - loan_amount - assumed_loans
    if down < 0:
        raise ValueError("Purchase with funds for the borrower needs separate treatment")
    financed = min(max(loan_amount - third_party_payments, Decimal(0)), closing_costs)
    return {
        "closing_costs": closing_costs,
        "closing_costs_financed": -financed,
        "down_payment": down,
        "deposit": -deposit,
        "funds_for_borrower": Decimal(0),
        "seller_credits": -seller_credits,
        "other_adjustments": other_adjustments,
        "cash_to_close": closing_costs - financed + down - deposit - seller_credits + other_adjustments,
    }


@implements("N-08")
def alternative_cash_to_close(loan_amount: Decimal, closing_costs: Decimal, payoffs: Decimal) -> dict[str, Decimal]:
    """Calculate the alternative no-seller table; a positive cash result is to the borrower."""
    if any(not x.is_finite() or x < 0 for x in (loan_amount, closing_costs, payoffs)):
        raise ValueError("Enter finite nonnegative loan, cost and payoff amounts")
    return {
        "loan_amount": loan_amount,
        "closing_costs": -closing_costs,
        "payoffs": -payoffs,
        "cash_to_close": loan_amount - closing_costs - payoffs,
        "closing_costs_financed": min(max(loan_amount - payoffs, Decimal(0)), closing_costs),
    }
