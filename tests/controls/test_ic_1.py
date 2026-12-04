"""IC-1: every decision references a valid delegation.

Requirement: "Every decision references a delegation row valid for the approver, exposure, risk rating and
exception status at the decision time."
Test: "Query decisions without a matching delegation: zero rows."
"""

import pytest

from los.errors import ControlError
from los.workflow.decision import decisions_without_delegation, record_decision
from los.workflow.states import status_of
from tests.controls.conftest import (
    EQUIPMENT_APP,
    EQUIPMENT_REQUEST,
    EQUIPMENT_TERMS,
    OPERATING_APP,
    OPERATING_REQUEST,
    OPERATING_TERMS,
)

pytestmark = pytest.mark.spec("IC-1")

# The seed holds this denial as history, with no delegation and no event. See the issue file
# `docs/spec/issues/e07-controls-seed-decision-has-no-delegation.md`.
SEEDED_DENIAL = "s07-dec-1"


def _decide(rt, application_id, request_id, terms, *, by, rating=5):
    return record_decision(rt, application_id, "approve", by=by, risk_rating=rating, approved_terms={request_id: terms})


def test_decisions_on_several_scenarios_all_have_a_delegation(crt):
    first = _decide(crt, OPERATING_APP, OPERATING_REQUEST, OPERATING_TERMS, by="u-appr1")
    second = _decide(crt, EQUIPMENT_APP, EQUIPMENT_REQUEST, EQUIPMENT_TERMS, by="u-appr2", rating=9)
    assert crt.store.get("credit_decision", first, "authority_basis").value == "DEL-AP1"
    assert crt.store.get("credit_decision", second, "authority_basis").value == "DEL-AP2"
    assert decisions_without_delegation(crt) == [SEEDED_DENIAL]
    # the query finds a decision whose delegation row is too small
    crt.conn.execute("UPDATE delegation SET max_exposure = '1.00' WHERE delegation_id = 'DEL-AP1'")
    assert decisions_without_delegation(crt) == [first, SEEDED_DENIAL]


def test_a_decision_outside_the_authority_can_not_be_recorded(crt):
    # the loan officer limit is 250,000 and the weakest rating of approver 1 is 10
    cases = [
        ("u-officer", 3, OPERATING_APP, OPERATING_REQUEST, {**OPERATING_TERMS, "amount": "900000.00"}),
        ("u-appr1", 12, EQUIPMENT_APP, EQUIPMENT_REQUEST, EQUIPMENT_TERMS),
        ("u-nobody", 5, EQUIPMENT_APP, EQUIPMENT_REQUEST, EQUIPMENT_TERMS),
    ]
    for by, rating, application_id, request_id, terms in cases:
        with pytest.raises(ControlError):
            _decide(crt, application_id, request_id, terms, by=by, rating=rating)
        assert status_of(crt, application_id) == "underwriting"
    assert crt.conn.execute("SELECT id FROM credit_decision").fetchall()[0][0] == SEEDED_DENIAL
    assert crt.conn.execute("SELECT count(*) FROM credit_decision").fetchone()[0] == 1
    assert decisions_without_delegation(crt) == [SEEDED_DENIAL]
