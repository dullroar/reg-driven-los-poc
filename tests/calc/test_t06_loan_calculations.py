"""T06 calculations use explicit evidence and retain exact amounts."""

from decimal import Decimal as D

import pytest

from los.calc.loan_calculations import FeeEvidence, classify_finance_charge, loan_calculations


@pytest.mark.spec("050")
def test_finance_charge_requires_evidence_and_splits_retention():
    missing = classify_finance_charge(FeeEvidence(amount=D("200")))
    assert missing.included_amount is None
    assert missing.reason
    excluded = classify_finance_charge(FeeEvidence(amount=D("200"), borrower_paid=True, cash_comparable=True))
    assert excluded.included_amount == D("0")
    assert excluded.reason
    partial = classify_finance_charge(
        FeeEvidence(
            amount=D("200"),
            borrower_paid=True,
            cash_comparable=False,
            required_for_credit=True,
            real_estate_service=True,
            bona_fide=True,
            reasonable=True,
            creditor_retained=D("25"),
            retained_exclusion_supported=False,
        )
    )
    assert partial.included_amount == D("25")
    assert partial.reason


@pytest.mark.spec("050")
def test_amount_financed_total_of_payments_and_total_interest():
    result = loan_calculations(
        principal=D("2500"),
        financed_non_finance=D("0"),
        prepaid_finance=D("40"),
        scheduled_principal=D("2500"),
        scheduled_interest=D("200"),
        mortgage_insurance=D("30"),
        borrower_loan_costs=D("50"),
        specific_credits=D("10"),
        prepaid_interest=D("-5"),
    )
    assert result.amount_financed == D("2460")
    assert result.finance_charge == D("240")
    assert result.total_of_payments == D("2770")
    assert result.total_interest_percentage == D("7.8")
