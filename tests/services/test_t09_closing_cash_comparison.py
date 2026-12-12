"""Compare the delivered Loan Estimate with final amounts at settlement."""

from decimal import Decimal

import pytest

from los.calc.closing_cash_comparison import (
    compare_cash_to_close,
    final_alternative_cash_to_close,
    final_purchase_cash_to_close,
)


def amounts(**values):
    return {key: Decimal(value) for key, value in values.items()}


def standard_estimate(closing_costs="12500.35"):
    return amounts(
        closing_costs=closing_costs,
        closing_costs_financed="0",
        down_payment="20000",
        deposit="-1000",
        funds_for_borrower="0",
        seller_credits="0",
        other_adjustments="0",
        cash_to_close=str(Decimal(closing_costs) + 19000),
    )


@pytest.mark.spec("N-08")
def test_closing_disclosure_cash_to_close_uses_exact_estimate_for_change():
    estimate = standard_estimate()
    displayed = {**estimate, **amounts(closing_costs="12500", cash_to_close="31500")}
    final = {**estimate, **amounts(closing_costs_paid_before="0")}
    rows = compare_cash_to_close(estimate, displayed, final, alternative=False)
    closing, *_, total = rows
    assert closing["estimate_exact"] == Decimal("12500.35")
    assert closing["estimate_display"] == "12500"
    assert closing["final_display"] == "12500.35"
    assert closing["changed"] is False
    assert closing["description"] == "No change."
    assert total["final_display"] == "31500.35"
    assert total["description"] is None


@pytest.mark.spec("N-08")
def test_closing_disclosure_cash_to_close_preserves_cent_change_and_actual_cost_reference():
    estimate = standard_estimate()
    displayed = {**estimate, **amounts(closing_costs="12500", cash_to_close="31500")}
    final = {
        **estimate,
        **amounts(closing_costs="12500.36", closing_costs_paid_before="-20", cash_to_close="31480.36"),
    }
    closing, paid, *_, total = compare_cash_to_close(
        estimate,
        displayed,
        final,
        alternative=False,
        cost_references=("Total Loan Costs",),
        tolerance_excess=Decimal("10.15"),
        refund_reference="Lender Credits",
    )
    assert closing["changed"] is True
    assert closing["description"] == (
        "See Total Loan Costs. The excess above the permitted increase is $10.15. See Lender Credits for the refund."
    )
    assert paid["estimate_display"] == "0"
    assert paid["final_display"] == "-20.00"
    assert paid["description"] == "You paid these costs before closing."
    assert total["changed"] is None
    assert total["final_display"] == "31480.36"


@pytest.mark.spec("N-08")
def test_closing_disclosure_alternative_cash_to_close_direction_and_financed_cap():
    estimate = amounts(loan_amount="150000", closing_costs="-5099", payoffs="-120000", cash_to_close="24901")
    final = amounts(loan_amount="150000", closing_costs="-5100", closing_costs_paid_before="200", payoffs="-120000")
    rows = compare_cash_to_close(estimate, estimate, final, alternative=True, cost_references=("Total Other Costs",))
    assert [row["key"] for row in rows] == [
        "loan_amount",
        "closing_costs",
        "closing_costs_paid_before",
        "payoffs",
        "cash_to_close",
        "closing_costs_financed",
    ]
    total, financed = rows[-2:]
    assert total["estimate_direction"] == total["final_direction"] == "to the borrower"
    assert total["final_display"] == "25100.00"
    assert total["description"] is None
    assert financed["estimate_display"] is None
    assert financed["final_display"] == "4900.00"
    final["payoffs"] = Decimal("-160000")
    total, financed = compare_cash_to_close(
        estimate, estimate, final, alternative=True, cost_references=("Total Other Costs",)
    )[-2:]
    assert total["final_display"] == "14900.00"
    assert total["final_direction"] == "from the borrower"
    assert financed["final_display"] == "0.00"


@pytest.mark.spec("N-08")
def test_closing_disclosure_cash_to_close_rejects_unknown_estimate_and_conflicting_final_totals():
    estimate = standard_estimate("12500")
    final = {**estimate, **amounts(closing_costs_paid_before="0", cash_to_close="100")}
    with pytest.raises(ValueError, match="Final cash to close"):
        compare_cash_to_close(estimate, estimate, final, alternative=False)
    with pytest.raises(ValueError, match="Loan Estimate amount for deposit"):
        compare_cash_to_close(
            {key: value for key, value in estimate.items() if key != "deposit"}, estimate, final, alternative=False
        )


@pytest.mark.spec("N-08")
def test_closing_disclosure_final_purchase_and_alternative_payments_before_closing():
    purchase = final_purchase_cash_to_close(
        **amounts(
            closing_costs="12500.35",
            borrower_paid_before="20.00",
            loan_amount="80000",
            sale_price="100000",
            assumed_loans="0",
            third_party_payments="100000",
            deposit="1000",
            seller_credits="0",
            other_adjustments="0",
        )
    )
    assert purchase["closing_costs_paid_before"] == Decimal("-20.00")
    assert purchase["cash_to_close"] == Decimal("31480.35")
    alternative = final_alternative_cash_to_close(
        **amounts(loan_amount="150000", closing_costs="5100", payoffs="120000", borrower_paid_before="200")
    )
    assert alternative["closing_costs_paid_before"] == Decimal("200")
    assert alternative["cash_to_close"] == Decimal("25100")
    assert alternative["closing_costs_financed"] == Decimal("4900")


@pytest.mark.spec("N-08")
def test_closing_disclosure_alternative_cash_to_close_copies_delivered_estimate_direction():
    estimate = amounts(loan_amount="1000", closing_costs="-1000.20", payoffs="0", cash_to_close="-0.20")
    displayed = {**estimate, **amounts(closing_costs="-1000", cash_to_close="0")}
    final = {**estimate, **amounts(closing_costs_paid_before="0")}
    total = compare_cash_to_close(estimate, displayed, final, alternative=True)[-2]
    assert total["estimate_display"] == "0"
    assert total["estimate_direction"] == "to the borrower"
    assert total["final_display"] == "0.20"
    assert total["final_direction"] == "from the borrower"
