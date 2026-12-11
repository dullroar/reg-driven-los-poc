"""Loan Estimate display calculations retain the exact underlying amounts."""

from decimal import Decimal as D

import pytest

from los.calc.loan_estimate import cost_subtotal, percent, projected_total


@pytest.mark.spec("N-08")
def test_loan_estimate_cost_subtotal_adds_displayed_lines():
    assert cost_subtotal([D("100.49"), D("100.49")]) == D("200")
    assert cost_subtotal([D("100.50"), D("100.50")]) == D("202")


@pytest.mark.spec("N-08")
def test_loan_estimate_projected_total_uses_rounded_insurance_and_escrow():
    assert projected_total(D("2000.49"), D("164.49"), D("0")) == D("2164")


@pytest.mark.spec("N-08")
def test_loan_estimate_percentage_drops_trailing_zeros():
    assert percent(D("2.4999")) == "2.5"
    assert percent(D("7.005")) == "7.005"
    assert percent(D("7.000")) == "7"


@pytest.mark.spec("N-08")
def test_loan_estimate_standard_purchase_cash_to_close():
    from los.calc.loan_estimate import purchase_cash_to_close

    result = purchase_cash_to_close(
        closing_costs=D("10000"),
        loan_amount=D("200000"),
        sale_price=D("250000"),
        assumed_loans=D("0"),
        third_party_payments=D("250000"),
        deposit=D("5000"),
        seller_credits=D("1000"),
        other_adjustments=D("200"),
    )
    assert result["down_payment"] == D("50000")
    assert result["cash_to_close"] == D("54200")


@pytest.mark.spec("N-08")
def test_loan_estimate_alternative_refinance_cash_to_close():
    from los.calc.loan_estimate import alternative_cash_to_close

    result = alternative_cash_to_close(D("200000"), D("10000"), D("195000"))
    assert result["cash_to_close"] == D("-5000")
    assert result["closing_costs_financed"] == D("5000")


@pytest.mark.spec("N-08")
def test_loan_estimate_alternative_refinance_paid_to_borrower():
    from los.calc.loan_estimate import alternative_cash_to_close

    result = alternative_cash_to_close(D("150000"), D("5099"), D("120000"))
    assert result["cash_to_close"] == D("24901")
    assert result["closing_costs_financed"] == D("5099")


@pytest.mark.spec("N-08")
def test_loan_estimate_purchase_rejects_unsupported_cash_out():
    from los.calc.loan_estimate import purchase_cash_to_close

    kwargs = dict(
        closing_costs=D("10000"),
        loan_amount=D("300000"),
        sale_price=D("250000"),
        assumed_loans=D("0"),
        third_party_payments=D("250000"),
        deposit=D("0"),
        seller_credits=D("0"),
        other_adjustments=D("0"),
    )
    with pytest.raises(ValueError, match="funds for the borrower"):
        purchase_cash_to_close(**kwargs)


@pytest.mark.spec("N-08")
def test_loan_estimate_five_year_comparison_rounds_after_adding_exact_amounts():
    from los.calc.loan_estimate import five_year_comparison

    result = five_year_comparison(
        payments=[(D("1000.004"), D("500.004"), D("100.004"))] * 60,
        loan_costs=D("500.004"),
    )
    assert result["total_exact"] == D("66500.484")
    assert result["total_disclosed"] == D("66500")
    assert result["principal_exact"] == D("30000.240")
    assert result["principal_disclosed"] == D("30000")


@pytest.mark.spec("N-08")
def test_loan_estimate_ap_and_air_have_distinct_conditions():
    from los.calc.loan_estimate import adjustable_tables

    assert adjustable_tables(payment_changes_other_than_rate=False, seasonal=False, rate_may_increase=True) == (
        False,
        True,
    )
    assert adjustable_tables(payment_changes_other_than_rate=True, seasonal=False, rate_may_increase=False) == (
        True,
        False,
    )
    with pytest.raises(ValueError, match="rate"):
        adjustable_tables(payment_changes_other_than_rate=False, seasonal=False, rate_may_increase=None)
