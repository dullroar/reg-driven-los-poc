"""Recalculate comparable APRs on a documented dated settlement schedule."""

from datetime import date
from decimal import Decimal, localcontext

import pytest

from los.calc.closing_disclosure_wait import dated_aprs_for_prepaid_charges


@pytest.mark.spec("N-08", "070")
def test_corrected_closing_disclosure_dated_apr_pair_keeps_the_odd_first_period():
    payments = [(date(2027, month, 1), Decimal("412")) for month in (2, 3, 4, 5)]
    actual, disclosed = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 1, 15),
        principal=Decimal("1600"),
        payments=payments,
        actual_prepaid_charge=Decimal("10"),
        disclosed_prepaid_charge=Decimal("-5"),
    )
    assert actual > disclosed > 0
    with localcontext() as context:
        context.prec = 45
        first_fraction = Decimal(17) / 30
        for apr, advance in [(actual, Decimal("1590")), (disclosed, Decimal("1605"))]:
            rate = apr / 1200
            payment_pv = sum(Decimal(412) / (1 + rate) ** period for period in range(4)) / (1 + first_fraction * rate)
            assert abs(payment_pv - advance) < Decimal("1e-23")


@pytest.mark.spec("N-08", "070")
def test_corrected_closing_disclosure_dated_apr_refuses_an_unestablished_monthly_schedule():
    with pytest.raises(ValueError, match="consecutive monthly"):
        dated_aprs_for_prepaid_charges(
            settlement_on=date(2027, 1, 15),
            principal=Decimal("1200"),
            payments=[(date(2027, 2, 1), Decimal("400")), (date(2027, 4, 1), Decimal("800"))],
            actual_prepaid_charge=Decimal("10"),
            disclosed_prepaid_charge=Decimal("0"),
        )
