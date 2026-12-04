"""Acceptance test AT-21: a fee before the consumer receives the Loan Estimate (gate G-01).

Specification Part II section 11, AT-21:

- Given: "TRID loan; Loan Estimate not yet received by the consumer"
- When: "A user tries to charge an appraisal fee"
- Then: "Blocked by G-01. A credit report fee is allowed"

The scenario is `s01-rural-home`: a consumer rural home loan that TRID covers (AR-04 `covered`). The seed holds
no event, so no Loan Estimate is on file. The test runs the rules for the application first, because a seed load
stores facts but does not store determinations. The fee act is `impose_fee`, the one way to create a fee.
"""

from decimal import Decimal

import pytest

from los.errors import ControlError
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.intake import record_intent_to_proceed
from los.workflow.events import events_of
from los.workflow.fees import impose_fee
from los.workflow.gates import check

pytestmark = pytest.mark.spec("AT-21")

APPLICATION = "s01-app-1"
CREDIT_REQUEST = "s01-cr-1"
APPLICANT = "s01-party-1"
OFFICER = "u-officer"
RECEIPT_BLOCKER = "G01_NO_LOAN_ESTIMATE_RECEIPT"
INTENT_BLOCKER = "G01_NO_INTENT_TO_PROCEED"


@pytest.fixture
def trid_rt(seeded_rt):
    """The seeded runtime with the rules run for s01. AR-04 is `covered` and no Loan Estimate is on file."""
    run_rules(seeded_rt, APPLICATION, by=OFFICER)
    assert determinations.effective_outcome(seeded_rt.conn, "AR-04", CREDIT_REQUEST) == "covered"
    assert events_of(seeded_rt, APPLICATION, "EV-05") == []
    return seeded_rt


def _fee_count(rt) -> int:
    row = rt.conn.execute("SELECT COUNT(*) FROM fee WHERE credit_request_id = ?", (CREDIT_REQUEST,)).fetchone()
    return int(row[0])


@pytest.mark.parametrize(
    ("intent_on_file", "expected_codes"),
    [
        (False, {RECEIPT_BLOCKER, INTENT_BLOCKER}),
        (True, {RECEIPT_BLOCKER}),
    ],
    ids=["no-intent-to-proceed", "intent-to-proceed-on-file"],
)
def test_appraisal_fee_is_blocked_by_g01(trid_rt, intent_on_file, expected_codes):
    """An appraisal fee is refused while the Loan Estimate is not received. The receipt alone blocks it."""
    if intent_on_file:
        record_intent_to_proceed(trid_rt, APPLICATION, by=OFFICER, method="telephone", who=APPLICANT)

    result = check(trid_rt, "G-01", APPLICATION, credit_request_id=CREDIT_REQUEST, fee_type="appraisal")
    assert result.passed is False
    assert {blocker.code for blocker in result.blockers} == expected_codes
    assert all(blocker.spec_id == "G-01" for blocker in result.blockers)

    before = _fee_count(trid_rt)
    with pytest.raises(ControlError) as raised:
        impose_fee(trid_rt, CREDIT_REQUEST, "appraisal", Decimal("450.00"), by=OFFICER)
    assert RECEIPT_BLOCKER in raised.value.message
    assert "G-01" in raised.value.message
    assert _fee_count(trid_rt) == before


def test_credit_report_fee_is_allowed(trid_rt):
    """A bona fide credit report fee passes G-01 before the Loan Estimate is received."""
    result = check(trid_rt, "G-01", APPLICATION, credit_request_id=CREDIT_REQUEST, fee_type="credit_report")
    assert result.passed is True
    assert result.blockers == ()

    before = _fee_count(trid_rt)
    fee_id = impose_fee(trid_rt, CREDIT_REQUEST, "credit_report", Decimal("25.00"), by=OFFICER)
    assert _fee_count(trid_rt) == before + 1

    facts = trid_rt.store.current("fee", fee_id)
    assert facts["fee_type"].value == "credit_report"
    assert facts["amount"].value == Decimal("25.00")
    assert facts["imposed_at"].value == trid_rt.clock.now()
