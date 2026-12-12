"""Assemble supported Closing Disclosure settlement comparison data."""

from decimal import Decimal, InvalidOperation

from los.calc.closing_cash_comparison import compare_cash_to_close, final_purchase_cash_to_close
from los.spec import implements


@implements("N-08")
def assemble_closing_disclosure(estimate, settlement, allocation, *, cost_references=(), seller_credit_references=()):
    """Compare a documented fixed purchase with its exact delivered estimate.

    This partial data builder does not establish the complete CD content, the
    actual executed terms, or the authority of its input evidence.
    """
    if estimate.get("alternative_cash_table") is not False or settlement.get("table") != "purchase":
        raise ValueError("This settlement comparison supports only a standard purchase.")
    try:
        prior = {key: Decimal(value) for key, value in estimate["cash_to_close"].items()}
        visible = {key: Decimal(value) for key, value in estimate["cash_to_close_display"].items()}
        fields = (
            "loan_amount",
            "sale_price",
            "assumed_loans",
            "third_party_payments",
            "deposit",
            "seller_credits",
            "other_adjustments",
        )
        values = {key: Decimal(settlement[key]) for key in fields}
        actual = final_purchase_cash_to_close(
            closing_costs=allocation["borrower_closing_costs"],
            borrower_paid_before=allocation["borrower_paid_before"],
            **values,
        )
        comparison = compare_cash_to_close(
            prior,
            visible,
            actual,
            alternative=False,
            cost_references=cost_references,
            seller_credit_references=seller_credit_references,
        )
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise ValueError("The final purchase and exact estimate need complete evidence.") from exc
    return {"settlement": dict(settlement), "cash_to_close_comparison": comparison}
