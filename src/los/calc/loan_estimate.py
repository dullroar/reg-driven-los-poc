"""Display calculations for Loan Estimate amounts under section 1026.37(o)(4)."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext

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
def prepaid_interest_line(
    *,
    principal: Decimal,
    rate: Decimal,
    settlement: date,
    scheduled_accrual: date,
    first_payment: date,
    prepaid: Decimal,
) -> dict:
    """Check a signed ACT/365 stub on a first-of-month regular schedule."""
    if not all(value.is_finite() for value in (principal, rate, prepaid)) or min(principal, rate) <= 0 or not prepaid:
        raise ValueError("A positive exact principal and rate and a nonzero prepaid amount are required.")
    if (
        scheduled_accrual.day != 1
        or first_payment.day != 1
        or (first_payment.year * 12 + first_payment.month) - (scheduled_accrual.year * 12 + scheduled_accrual.month)
        != 1
    ):
        raise ValueError("Scheduled interest must begin one regular month before the first payment.")
    days = (scheduled_accrual - settlement).days
    if not days or settlement >= first_payment:
        raise ValueError("Settlement must occur before the first payment and differ from the scheduled accrual date.")
    cents = Decimal("0.01")
    with localcontext() as ctx:
        ctx.prec = 50
        daily = principal * rate / 36500
        if (daily * days).quantize(cents, ROUND_HALF_UP) != prepaid:
            raise ValueError("The prepaid amount does not match the documented days and ACT/365 terms.")
        return {
            "days": abs(days),
            "is_credit": days < 0,
            "daily_display": daily.quantize(cents, ROUND_HALF_UP),
            "amount": prepaid,
            "display_amount": -_whole(-prepaid) if prepaid < 0 else _whole(prepaid),
            "rate": percent(rate),
            "settlement_on": settlement,
            "scheduled_accrual_on": scheduled_accrual,
        }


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
    values = (loan_amount, sale_price, assumed_loans, third_party_payments, deposit, seller_credits)
    if any(not x.is_finite() or x < 0 for x in values) or not all(
        x.is_finite() for x in (closing_costs, other_adjustments)
    ):
        raise ValueError("Enter finite nonnegative purchase amounts and finite signed costs and adjustments")
    down = sale_price - loan_amount - assumed_loans
    if down < 0:
        raise ValueError("Purchase with funds for the borrower needs separate treatment")
    financed = min(max(loan_amount - third_party_payments, Decimal(0)), max(closing_costs, Decimal(0)))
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
    if any(not x.is_finite() or x < 0 for x in (loan_amount, payoffs)) or not closing_costs.is_finite():
        raise ValueError("Enter finite nonnegative loan and payoff amounts and finite signed closing costs")
    return {
        "loan_amount": loan_amount,
        "closing_costs": -closing_costs,
        "payoffs": -payoffs,
        "cash_to_close": loan_amount - closing_costs - payoffs,
        "closing_costs_financed": min(max(loan_amount - payoffs, Decimal(0)), max(closing_costs, Decimal(0))),
    }


@implements("N-08")
def five_year_comparison(
    *, payments: list[tuple[Decimal, Decimal, Decimal]], loan_costs: Decimal
) -> dict[str, Decimal]:
    """Sum up to 60 monthly payments, principal, and insurance before rounding.

    Each tuple is principal and interest, principal included in that payment,
    and mortgage insurance. The caller must establish the schedule and loan costs.
    """
    if not payments or len(payments) > 60 or not loan_costs.is_finite() or loan_costs < 0:
        raise ValueError("Enter the scheduled payments through month 60 and nonnegative loan costs")
    for principal_interest, principal, insurance in payments:
        if (
            any(not amount.is_finite() or amount < 0 for amount in (principal_interest, principal, insurance))
            or principal > principal_interest
        ):
            raise ValueError("Each payment needs valid principal, interest and insurance amounts")
    total = loan_costs + sum((pi + insurance for pi, _, insurance in payments), Decimal(0))
    principal = sum((principal for _, principal, _ in payments), Decimal(0))
    return {
        "total_exact": total,
        "total_disclosed": _whole(total),
        "principal_exact": principal,
        "principal_disclosed": _whole(principal),
    }


@implements("N-08")
def adjustable_tables(
    *, payment_changes_other_than_rate: bool, seasonal: bool, rate_may_increase: bool
) -> tuple[bool, bool]:
    """Return whether the AP and AIR tables apply from established contract facts."""
    if not isinstance(payment_changes_other_than_rate, bool) or not isinstance(seasonal, bool):
        raise ValueError("Payment change and seasonal payment evidence is required")
    if not isinstance(rate_may_increase, bool):
        raise ValueError("Evidence whether the interest rate may increase is required")
    return payment_changes_other_than_rate or seasonal, rate_may_increase
