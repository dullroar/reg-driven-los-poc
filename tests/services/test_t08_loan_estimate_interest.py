"""Prepaid interest is not a scheduled payment and uses actual estimated closing days."""

from datetime import date
from decimal import Decimal

import pytest

from los.calc.loan_estimate import prepaid_interest_line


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
