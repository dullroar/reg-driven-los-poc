"""Exact documented Closing Disclosure facts used in HMDA."""

from decimal import Decimal

import pytest

from los.notices.closing_purchase import purchase_penalty_terms


@pytest.mark.spec("N-08", "119")
def test_hmda_closing_disclosure_penalty_months_are_not_the_display_year():
    terms = purchase_penalty_terms(
        {"prepayment_penalty": True, "penalty_terms": {"months": 18, "maximum": "1567.89"}}, 360
    )
    assert terms["prepayment_penalty_months"] == 18
    assert terms["prepayment_penalty_year_display"] == 2
    assert terms["prepayment_penalty_maximum"] == Decimal("1567.89")
    assert terms["prepayment_penalty_maximum_display"] == Decimal("1568")
    assert purchase_penalty_terms({"prepayment_penalty": False}, 360)["prepayment_penalty_months"] is None


@pytest.mark.spec("N-08", "119")
def test_hmda_closing_disclosure_penalty_requires_documented_valid_term():
    with pytest.raises(ValueError, match="exact term"):
        purchase_penalty_terms({"prepayment_penalty": True}, 360)
    with pytest.raises(ValueError, match="exact term"):
        purchase_penalty_terms({"prepayment_penalty": True, "penalty_terms": {"months": 361, "maximum": "100.00"}}, 360)
