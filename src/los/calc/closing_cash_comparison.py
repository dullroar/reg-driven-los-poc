"""Cash-to-close comparisons under §1026.38(e) and (i)."""

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal

from los.calc.loan_estimate import alternative_cash_to_close, purchase_cash_to_close
from los.spec import implements

_ZERO = Decimal(0)
_WHOLE = Decimal("1")
_CENT = Decimal("0.01")
_COMMON = (
    ("closing_costs", "Total Closing Costs"),
    ("closing_costs_paid_before", "Closing Costs Paid Before Closing"),
)
_STANDARD = (
    *_COMMON,
    ("closing_costs_financed", "Closing Costs Financed"),
    ("down_payment", "Down Payment/Funds from Borrower"),
    ("deposit", "Deposit"),
    ("funds_for_borrower", "Funds for Borrower"),
    ("seller_credits", "Seller Credits"),
    ("other_adjustments", "Adjustments and Other Credits"),
)
_ALTERNATIVE = (("loan_amount", "Loan Amount"), *_COMMON, ("payoffs", "Total Payoffs and Payments"))


def _read(values: Mapping[str, Decimal], key: str, column: str) -> Decimal:
    value = values.get(key)
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"{column} amount for {key.replace('_', ' ')} is missing or invalid.")
    return value


def _show(value: Decimal, unit: Decimal) -> str:
    rounded = value.quantize(unit, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def _direction(value: Decimal) -> str:
    return "from the borrower" if value < 0 else "to the borrower"


def _paid_before(amount: Decimal) -> Decimal:
    if not amount.is_finite() or amount < 0:
        raise ValueError("The amount paid before closing must be nonnegative and finite.")
    return amount


def _alternative_financed(
    loan_amount: Decimal, payoffs: Decimal, closing_costs: Decimal, paid_before: Decimal
) -> Decimal:
    available = max(_ZERO, loan_amount + payoffs)
    payable = max(_ZERO, -closing_costs - paid_before)
    return min(available, payable)


@implements("N-08")
def final_purchase_cash_to_close(
    *,
    closing_costs: Decimal,
    borrower_paid_before: Decimal,
    loan_amount: Decimal,
    sale_price: Decimal,
    assumed_loans: Decimal,
    third_party_payments: Decimal,
    deposit: Decimal,
    seller_credits: Decimal,
    other_adjustments: Decimal,
) -> dict[str, Decimal]:
    """Calculate the final column for a simple purchase with borrower funds due."""
    paid_before = _paid_before(borrower_paid_before)
    rows = purchase_cash_to_close(
        closing_costs=closing_costs,
        loan_amount=loan_amount,
        sale_price=sale_price,
        assumed_loans=assumed_loans,
        third_party_payments=third_party_payments,
        deposit=deposit,
        seller_credits=seller_credits,
        other_adjustments=other_adjustments,
    )
    rows["closing_costs_paid_before"] = -paid_before
    rows["cash_to_close"] -= paid_before
    return rows


@implements("N-08")
def final_alternative_cash_to_close(
    *, loan_amount: Decimal, closing_costs: Decimal, payoffs: Decimal, borrower_paid_before: Decimal
) -> dict[str, Decimal]:
    """Calculate the final column of the alternative table using actual payoffs."""
    paid_before = _paid_before(borrower_paid_before)
    rows = alternative_cash_to_close(loan_amount, closing_costs, payoffs)
    rows["closing_costs_paid_before"] = paid_before
    rows["cash_to_close"] += paid_before
    rows["closing_costs_financed"] = _alternative_financed(
        rows["loan_amount"], rows["payoffs"], rows["closing_costs"], paid_before
    )
    return rows


def _references(headings: tuple[str, ...], description: str) -> str:
    if not headings or any(not heading.strip() for heading in headings):
        raise ValueError(f"Identify the disclosure sections for the change in {description}.")
    return f"See {' and '.join(headings)}."


def _describe_change(
    key: str,
    estimate: Decimal,
    final: Decimal,
    cost_references: tuple[str, ...],
    seller_credit_references: tuple[str, ...],
    tolerance_excess: Decimal | None,
    refund_reference: str | None,
) -> str:
    if key == "closing_costs":
        details = _references(cost_references, "closing costs")
        if tolerance_excess:
            details += f" The excess above the permitted increase is ${_show(tolerance_excess, _CENT)}."
            if refund_reference:
                details += f" See {refund_reference} for the refund."
        return details
    if key == "seller_credits":
        return _references(seller_credit_references, "seller credits")
    if key in {"loan_amount", "down_payment", "deposit", "funds_for_borrower"}:
        increased = abs(final) > abs(estimate)
        direction = "increased" if increased else "decreased"
        if key == "loan_amount":
            return f"This amount {direction}."
        if key == "funds_for_borrower":
            return f"Your available loan funds {direction}."
        return f"You {direction} this payment. See the borrower's transaction summary."
    return {
        "closing_costs_paid_before": "You paid these costs before closing.",
        "closing_costs_financed": "Financed closing costs are included in the loan amount.",
        "payoffs": "See Payoffs and Payments.",
        "other_adjustments": "See the adjustments and credits in the borrower's transaction summary.",
    }[key]


@implements("N-08")
def compare_cash_to_close(
    estimate: Mapping[str, Decimal],
    estimate_display: Mapping[str, Decimal],
    final: Mapping[str, Decimal],
    *,
    alternative: bool,
    cost_references: tuple[str, ...] = (),
    seller_credit_references: tuple[str, ...] = (),
    tolerance_excess: Decimal | None = None,
    refund_reference: str | None = None,
) -> list[dict]:
    """Use the delivered estimate for display and its exact amounts for comparison."""
    if tolerance_excess is not None and (not tolerance_excess.is_finite() or tolerance_excess < 0):
        raise ValueError("The tolerance excess must be nonnegative and finite.")
    if refund_reference is not None and not tolerance_excess:
        raise ValueError("A refund reference needs a documented tolerance excess.")
    columns = _ALTERNATIVE if alternative else _STANDARD
    before = "closing_costs_paid_before"
    exact = {key: _read(estimate, key, "Loan Estimate") for key, _ in columns if key != before}
    shown = {key: _read(estimate_display, key, "Displayed Loan Estimate") for key, _ in columns if key != before}
    exact[before] = shown[before] = _ZERO
    actual = {key: _read(final, key, "Final") for key, _ in columns}
    if (alternative and actual[before] < 0) or (not alternative and actual[before] > 0):
        raise ValueError("Closing costs paid before closing must use the selected table's sign.")
    estimate_total = _read(estimate, "cash_to_close", "Loan Estimate")
    if sum(exact.values(), _ZERO) != estimate_total:
        raise ValueError("Loan Estimate cash to close does not match its component amounts.")
    final_total = sum(actual.values(), _ZERO)
    if "cash_to_close" in final and _read(final, "cash_to_close", "Final") != final_total:
        raise ValueError("Final cash to close does not match its component amounts.")
    exact["cash_to_close"] = estimate_total
    shown["cash_to_close"] = _read(estimate_display, "cash_to_close", "Displayed Loan Estimate")
    actual["cash_to_close"] = final_total
    if any(amount != amount.to_integral_value() for amount in shown.values()):
        raise ValueError("The displayed Loan Estimate amounts must be whole dollars.")
    rows = []
    for key, label in (*columns, ("cash_to_close", "Cash to Close")):
        prior, latest = exact[key], actual[key]
        total = key == "cash_to_close"
        changed = None if total else latest != prior
        description = None
        if changed is False:
            description = "No change."
        elif changed:
            description = _describe_change(
                key, prior, latest, cost_references, seller_credit_references, tolerance_excess, refund_reference
            )
        row = {
            "key": key,
            "label": label,
            "estimate_exact": prior,
            "estimate_display": _show(abs(shown[key]) if total and alternative else shown[key], _WHOLE),
            "final": latest,
            "final_display": _show(abs(latest) if total and alternative else latest, _CENT),
            "changed": changed,
            "description": description,
        }
        if total and alternative:
            row["estimate_direction"] = _direction(shown[key])
            row["final_direction"] = _direction(latest)
        rows.append(row)
    if alternative:
        financed = _alternative_financed(
            actual["loan_amount"], actual["payoffs"], actual["closing_costs"], actual[before]
        )
        rows.append(
            {
                "key": "closing_costs_financed",
                "label": "Closing Costs Financed",
                "estimate_exact": None,
                "estimate_display": None,
                "final": financed,
                "final_display": _show(financed, _CENT),
                "changed": None,
                "description": None,
            }
        )
    return rows
