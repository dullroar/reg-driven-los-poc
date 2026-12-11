"""Prepaid interest is not a scheduled payment and uses actual estimated closing days."""

from datetime import date
from decimal import Decimal

import pytest

from los.calc.loan_estimate import prepaid_interest_line, purchase_cash_to_close


@pytest.mark.spec("N-08")
def test_loan_estimate_prepaid_interest_credit_keeps_negative_sign_through_cash_to_close():
    line = prepaid_interest_line(
        principal=Decimal("186000"),
        rate=Decimal("6.375"),
        settlement=date(2027, 3, 20),
        scheduled_accrual=date(2027, 3, 1),
        first_payment=date(2027, 4, 1),
        prepaid=Decimal("-617.24"),
    )
    assert line["days"] == 19
    assert line["is_credit"] is True
    assert line["amount"] == Decimal("-617.24")
    assert line["display_amount"] == Decimal("-617")
    cash = purchase_cash_to_close(
        closing_costs=line["amount"],
        loan_amount=Decimal("186000"),
        sale_price=Decimal("210000"),
        assumed_loans=Decimal(0),
        third_party_payments=Decimal("210000"),
        deposit=Decimal(0),
        seller_credits=Decimal(0),
        other_adjustments=Decimal(0),
    )
    assert cash["closing_costs_financed"] == 0
    assert cash["cash_to_close"] == Decimal("23382.76")


@pytest.mark.spec("N-08")
def test_loan_estimate_prepaid_interest_keeps_exact_total_and_rendered_per_diem_separate():
    line = prepaid_interest_line(
        principal=Decimal("186000"),
        rate=Decimal("6.375"),
        settlement=date(2027, 3, 2),
        scheduled_accrual=date(2027, 4, 1),
        first_payment=date(2027, 5, 1),
        prepaid=Decimal("974.59"),
    )
    assert line["days"] == 30
    assert line["daily_display"] == Decimal("32.49")
    assert line["amount"] == Decimal("974.59")
    assert line["display_amount"] == Decimal("975")
    assert line["rate"] == "6.375"


@pytest.mark.spec("N-08")
def test_loan_estimate_prepaid_interest_refuses_unreconciled_amount():
    with pytest.raises(ValueError, match="does not match the documented days"):
        prepaid_interest_line(
            principal=Decimal("186000"),
            rate=Decimal("6.375"),
            settlement=date(2027, 3, 2),
            scheduled_accrual=date(2027, 4, 1),
            first_payment=date(2027, 5, 1),
            prepaid=Decimal("974.70"),
        )


@pytest.mark.spec("N-08")
def test_loan_estimate_prepaid_interest_refuses_nonmonthly_schedule_boundary():
    with pytest.raises(ValueError, match="one regular month"):
        prepaid_interest_line(
            principal=Decimal("186000"),
            rate=Decimal("6.375"),
            settlement=date(2027, 3, 2),
            scheduled_accrual=date(2027, 4, 2),
            first_payment=date(2027, 5, 1),
            prepaid=Decimal("974.59"),
        )
