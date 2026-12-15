"""IC-3: three-way term reconciliation.

Requirement: "Three-way term reconciliation: approved terms, executed documents, booked loan. Differences block
G-05 or G-07."
Test: "Seed a one-basis-point rate difference: booking blocked."
"""

import pytest

from los.errors import ControlError
from los.services.decision import accept_commitment
from los.workflow.closing import book, consummate, record_executed_terms
from los.workflow.decision import record_decision
from los.workflow.events import events_of
from los.workflow.states import status_of
from los.workflow.terms import reconcile
from tests.controls.conftest import (
    CLASSIFICATION,
    OPERATING_APP,
    OPERATING_REQUEST,
    OPERATING_TERMS,
    fund_loan,
)

pytestmark = pytest.mark.spec("IC-3")


@pytest.fixture
def funded(crt):
    """The operating loan of the seed: approved, executed with equal terms, consummated and funded."""
    crt.store.set(
        "credit_request",
        OPERATING_REQUEST,
        "expected_closing_date",
        crt.clock.today(),
        source="system_derived",
        collected_by="u-officer",
    )
    return fund_loan(crt, OPERATING_APP, OPERATING_REQUEST, OPERATING_TERMS)


def test_a_one_basis_point_difference_in_the_booked_rate_blocks_booking(funded, crt):
    with pytest.raises(ControlError, match="G07_TERMS_DIFFER"):
        book(crt, funded, {**OPERATING_TERMS, "rate": "6.510"}, CLASSIFICATION, by="u-closer")
    assert status_of(crt, OPERATING_APP) == "funded"
    assert events_of(crt, OPERATING_APP, "EV-18") == []
    assert crt.conn.execute("SELECT count(*) FROM origination_snapshot").fetchone()[0] == 0
    assert reconcile(crt, OPERATING_REQUEST, "approved", "executed") == []
    # the equal terms book
    book(crt, funded, OPERATING_TERMS, CLASSIFICATION, by="u-closer")
    assert status_of(crt, OPERATING_APP) == "booked"
    assert reconcile(crt, OPERATING_REQUEST, "approved", "booked") == []


def test_a_one_basis_point_difference_in_the_executed_rate_blocks_consummation(crt):
    record_decision(
        crt, OPERATING_APP, "approve", by="u-appr1", risk_rating=5, approved_terms={OPERATING_REQUEST: OPERATING_TERMS}
    )
    record_executed_terms(crt, OPERATING_REQUEST, {**OPERATING_TERMS, "rate": "6.490"}, by="u-closer")
    accept_commitment(crt, OPERATING_APP, by="u-officer")
    with pytest.raises(ControlError, match="G05_TERMS_DIFFER"):
        consummate(crt, OPERATING_APP, by="u-closer", consummation_date=crt.clock.today())
    assert status_of(crt, OPERATING_APP) == "closing_prep"
    assert crt.conn.execute("SELECT count(*) FROM loan").fetchone()[0] == 0
