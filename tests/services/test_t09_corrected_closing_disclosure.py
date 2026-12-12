"""A corrected CD decision reads the prior disclosure and the actual dated schedule."""

from datetime import date
from decimal import ROUND_HALF_UP
from decimal import Decimal as D

import pytest

from los.calc.closing_disclosure_wait import dated_aprs_for_prepaid_charges
from los.notices.corrected_closing_disclosure import corrected_wait_decision


def test_corrected_closing_disclosure_fee_only_wait_uses_actual_apr_impact():
    schedule = [(date(2027 + ((i + 3) // 12), ((i + 3) % 12) + 1, 1), D("100")) for i in range(12)]
    actual, corresponding = dated_aprs_for_prepaid_charges(
        settlement_on=date(2027, 3, 1),
        principal=D("1000"),
        payments=schedule,
        actual_prepaid_charge=D("150"),
        disclosed_prepaid_charge=D("0"),
    )
    previous = {
        "credit_request_id": "r1",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "apr": str(corresponding.quantize(D(".001"), rounding=ROUND_HALF_UP)),
        "finance_charge": "200",
        "prepaid_finance_charge": "0",
        "loan_amount": "1000",
        "settlement_on": "2027-03-01",
        "payments": [(day.isoformat(), str(amount)) for day, amount in schedule],
    }
    current = {
        "credit_request_id": "r1",
        "product": "Fixed Rate",
        "prepayment_penalty": False,
        "finance_charge": "350",
        "prepaid_finance_charge": "150",
        "loan_amount": "1000",
        "settlement_on": "2027-03-01",
        "payments": [(day.isoformat(), str(amount)) for day, amount in schedule],
        "irregular": False,
    }
    result = corrected_wait_decision(previous, current)
    assert result["new_wait_required"]
    assert result["actual_apr"] == actual
    with pytest.raises(ValueError, match="request"):
        corrected_wait_decision(previous, {**current, "credit_request_id": "other"})


def test_corrected_closing_disclosure_product_or_added_penalty_needs_wait_even_with_changed_schedule():
    previous = {"credit_request_id": "r", "product": "Fixed Rate", "prepayment_penalty": False}
    actual = {"credit_request_id": "r", "product": "5/1 Adjustable Rate", "prepayment_penalty": False}
    assert corrected_wait_decision(previous, actual)["new_wait_required"]
    actual.update(product="Fixed Rate", prepayment_penalty=True)
    assert corrected_wait_decision(previous, actual)["new_wait_required"]
