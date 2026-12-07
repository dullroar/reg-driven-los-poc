"""IC-2: the system enforces incompatible duties.

Requirement: "Incompatible duties are enforced by the system: enter facts versus approve; order valuation versus
decide; authorize versus release disbursement; change payee versus release."
Test: "Attempt each pair with one user: blocked, or a compensating-control record is required."
"""

from decimal import Decimal

import pytest

from los.controls import (
    AUTHORIZE_VS_RELEASE,
    CHANGE_PAYEE_VS_RELEASE,
    DUTY_PAIRS,
    ENTER_FACTS_VS_APPROVE,
    ORDER_VALUATION_VS_DECIDE,
    check_duty_pair,
    record_compensating_control,
    who_entered,
)
from los.errors import ControlError
from los.workflow.closing import authorize_disbursement, change_payee
from los.workflow.decision import decisions_without_delegation, record_decision
from los.workflow.gates import check
from los.workflow.states import status_of
from tests.controls.conftest import OPERATING_APP, OPERATING_REQUEST, OPERATING_TERMS

pytestmark = pytest.mark.spec("IC-2")

STATEMENT = "s02-fs-llc"
SEEDED_DENIAL = "s07-dec-1"  # see the issue file e07-controls-seed-decision-has-no-delegation


def _compensate(rt, pair, user, approver="u-appr2"):
    return record_compensating_control(
        rt,
        OPERATING_APP,
        pair,
        reason="The office is small. A second officer reviewed the file.",
        approved_by=approver,
        first_users={user},
        second_user=user,
    )


def test_the_four_pairs_are_the_four_pairs_of_the_requirement():
    assert set(DUTY_PAIRS) == {
        ENTER_FACTS_VS_APPROVE,
        ORDER_VALUATION_VS_DECIDE,
        AUTHORIZE_VS_RELEASE,
        CHANGE_PAYEE_VS_RELEASE,
    }


def test_enter_facts_versus_approve(crt):
    """The user who changed a financial fact of the application can not approve it, unless a control exists."""
    crt.store.set(
        "financial_statement",
        STATEMENT,
        "gross_cash_farm_income",
        Decimal("810000.00"),
        source="system_derived",
        collected_by="u-appr1",
        change_reason="The applicant gave a corrected figure.",
    )
    assert "u-appr1" in who_entered(crt, "financial_statement", [STATEMENT])
    terms = {OPERATING_REQUEST: OPERATING_TERMS}
    with pytest.raises(ControlError, match="compensating control"):
        record_decision(crt, OPERATING_APP, "approve", by="u-appr1", risk_rating=5, approved_terms=terms)
    assert status_of(crt, OPERATING_APP) == "underwriting"
    # another approver does not enter the pair
    # a compensating control, approved by a third user, lets the same user decide
    _compensate(crt, ENTER_FACTS_VS_APPROVE, "u-appr1")
    decision_id = record_decision(crt, OPERATING_APP, "approve", by="u-appr1", risk_rating=5, approved_terms=terms)
    assert status_of(crt, OPERATING_APP) == "approved"
    assert decisions_without_delegation(crt) == [SEEDED_DENIAL]
    assert crt.store.get("credit_decision", decision_id, "decided_by").value == ["u-appr1"]


def test_order_valuation_versus_decide(crt):
    """The user who ordered a valuation can not decide the application, unless a control exists."""
    users = who_entered(crt, "valuation", [row[0] for row in crt.conn.execute("SELECT id FROM valuation")])
    assert users, "The seed has valuations with a user."
    user = sorted(users)[0]
    check_duty_pair(crt, OPERATING_APP, ORDER_VALUATION_VS_DECIDE, users, "u-appr2" if user != "u-appr2" else "u-appr1")
    with pytest.raises(ControlError, match="compensating control"):
        check_duty_pair(crt, OPERATING_APP, ORDER_VALUATION_VS_DECIDE, users, user)
    _compensate(crt, ORDER_VALUATION_VS_DECIDE, user, approver="u-appr1" if user != "u-appr1" else "u-appr2")
    check_duty_pair(crt, OPERATING_APP, ORDER_VALUATION_VS_DECIDE, users, user)


@pytest.fixture
def disbursement(crt):
    """A loan row for the operating request and a disbursement that `u-fauth` authorizes."""
    crt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('s02-loan', ?, ?, 'u-closer')",
        (OPERATING_REQUEST, crt.clock.now().isoformat()),
    )
    return authorize_disbursement(
        crt, "s02-loan", "150000.00", "Operating Supply Co", by="u-fauth", payee_verification="call-back"
    )


def _codes(rt, disbursement_id, releaser):
    result = check(rt, "G-06", OPERATING_APP, disbursement_id=disbursement_id, released_by=releaser)
    return [blocker.code for blocker in result.blockers]


def test_authorize_versus_release(crt, disbursement):
    assert "G06_AUTHORIZER_IS_RELEASER" in _codes(crt, disbursement, "u-fauth")
    assert "G06_AUTHORIZER_IS_RELEASER" not in _codes(crt, disbursement, "u-frel")
    _compensate(crt, AUTHORIZE_VS_RELEASE, "u-fauth")
    assert "G06_AUTHORIZER_IS_RELEASER" in _codes(crt, disbursement, "u-fauth")


def test_change_payee_versus_release(crt, disbursement):
    change_payee(
        crt, disbursement, "Operating Feed Co", by="u-frel", payee_verification="invoice", reason="A new invoice."
    )
    assert "G06_PAYEE_CHANGER_IS_RELEASER" in _codes(crt, disbursement, "u-frel")
    assert "G06_PAYEE_CHANGER_IS_RELEASER" not in _codes(crt, disbursement, "u-appr2")
    _compensate(crt, CHANGE_PAYEE_VS_RELEASE, "u-frel")
    assert "G06_PAYEE_CHANGER_IS_RELEASER" not in _codes(crt, disbursement, "u-frel")


def test_a_compensating_control_needs_a_third_user(crt):
    for approver in ("u-appr1", "u-uw1"):
        with pytest.raises(ControlError):
            record_compensating_control(
                crt,
                OPERATING_APP,
                ENTER_FACTS_VS_APPROVE,
                reason="Reason",
                approved_by=approver,
                first_users={"u-uw1"},
                second_user="u-appr1",
            )
    assert crt.conn.execute("SELECT count(*) FROM compensating_control").fetchone()[0] == 0


def test_existing_control_does_not_allow_its_approver_to_do_both_duties(crt):
    record_compensating_control(
        crt,
        OPERATING_APP,
        ENTER_FACTS_VS_APPROVE,
        reason="Independent review.",
        approved_by="u-appr2",
        first_users={"u-appr1"},
        second_user="u-appr1",
    )
    with pytest.raises(ControlError, match="compensating control"):
        check_duty_pair(crt, OPERATING_APP, ENTER_FACTS_VS_APPROVE, {"u-appr2"}, "u-appr2")
