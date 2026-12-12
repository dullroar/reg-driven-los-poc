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


@pytest.mark.spec("AT-65")
@pytest.mark.parametrize("alternative", [False, True])
@pytest.mark.parametrize(("change", "expected"), [("0.00", False), ("0.01", True)])
def test_closing_disclosure_cost_comparison_keeps_cents_in_both_tables(alternative, change, expected):
    if alternative:
        estimate = amounts(loan_amount="200000", closing_costs="-12500.35", payoffs="-180000", cash_to_close="7499.65")
        difference = -Decimal(change)
    else:
        estimate = standard_estimate()
        difference = Decimal(change)
    displayed = {key: value.quantize(Decimal(1)) for key, value in estimate.items()}
    final = {
        **estimate,
        "closing_costs": estimate["closing_costs"] + difference,
        "closing_costs_paid_before": Decimal(0),
        "cash_to_close": estimate["cash_to_close"] + difference,
    }
    rows = compare_cash_to_close(
        estimate, displayed, final, alternative=alternative, cost_references=("Total Loan Costs",)
    )
    closing = next(row for row in rows if row["key"] == "closing_costs")
    total = next(row for row in rows if row["key"] == "cash_to_close")
    assert closing["changed"] is expected
    assert closing["description"] == ("See Total Loan Costs." if expected else "No change.")
    assert total["changed"] is None and total["description"] is None


@pytest.mark.spec("AT-73")
def test_closing_disclosure_purchase_cash_to_close_with_lender_and_seller_credits():
    result = final_purchase_cash_to_close(
        **amounts(
            closing_costs="9700",
            borrower_paid_before="450",
            loan_amount="240000",
            sale_price="300000",
            assumed_loans="0",
            third_party_payments="300000",
            deposit="10000",
            seller_credits="2000",
            other_adjustments="300",
        )
    )
    assert result["closing_costs"] == Decimal("9950") - Decimal("250")
    assert result["closing_costs_paid_before"] == Decimal("-450")
    assert result["down_payment"] == Decimal("60000")
    assert result["cash_to_close"] == Decimal("57550")


@pytest.mark.spec("AT-74")
def test_closing_disclosure_alternative_cash_to_close_for_refinance_paid_to_borrower():
    result = final_alternative_cash_to_close(
        **amounts(loan_amount="200000", closing_costs="6000", payoffs="180000", borrower_paid_before="400")
    )
    assert result["closing_costs_paid_before"] == Decimal("400")
    assert result["cash_to_close"] == Decimal("14400")
    assert result["closing_costs_financed"] == Decimal("5600")
