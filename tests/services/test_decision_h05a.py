"""Decision services: the review of the reasons (G-04) and the approval of a compensating control (IC-2)."""

import contextlib

import pytest

from los.controls import ENTER_FACTS_VS_APPROVE
from los.errors import ControlError
from los.services import decision as service
from los.workflow.gates import check
from tests.services.test_decision import APP, APPROVER, REVIEWER, deny, drt  # noqa: F401

pytestmark = pytest.mark.spec("G-04", "023", "IC-2", "200")

USER_A = "u-officer"
USER_B = "u-uw1"
USER_C = "u-other"


@contextlib.contextmanager
def refused(spec_id):
    """Expect a `ControlError` that carries the specification ID."""
    with pytest.raises(ControlError) as caught:
        yield
    assert spec_id in caught.value.spec_ids


def test_the_decider_can_not_confirm_the_reasons_and_another_user_can(drt):  # noqa: F811
    decision_id = deny(drt)
    with refused("G-04"):
        service.confirm_reasons(drt, decision_id, by=APPROVER)
    service.confirm_reasons(drt, decision_id, by=REVIEWER)
    blockers = {b.code for b in check(drt, "G-04", APP, decision_id=decision_id).blockers}
    assert "G04_REASONS_NOT_REVIEWED" not in blockers
    assert "G04_REVIEWER_IS_DECIDER" not in blockers


def test_a_decision_with_no_reasons_is_refused(drt):  # noqa: F811
    decision_id = service.decide(
        drt, APP, "approve", by=APPROVER, risk_rating=5, approved_terms={"CR1": {"payment_amount": "2500.00"}}
    )
    with refused("G-04"):
        service.confirm_reasons(drt, decision_id, by=REVIEWER)


def request(rt):
    rt.conn.execute(
        "INSERT OR IGNORE INTO app_user (user_id, display_name, roles) VALUES (?, ?, '[\"approver\"]')",
        (USER_C, USER_C),
    )
    return service.request_compensating_control(
        rt,
        APP,
        ENTER_FACTS_VS_APPROVE,
        reason="One person on duty.",
        first_users=[USER_A],
        second_user=USER_B,
        by=USER_A,
    )


def test_the_requester_can_not_approve(drt):  # noqa: F811
    request_id = request(drt)
    with refused("IC-2"):
        service.approve_compensating_control(drt, request_id, by=USER_A)


def test_a_duty_user_can_not_approve(drt):  # noqa: F811
    request_id = request(drt)
    with refused("IC-2"):
        service.approve_compensating_control(drt, request_id, by=USER_B)
    assert drt.conn.execute("SELECT count(*) FROM compensating_control").fetchone()[0] == 0


def test_another_user_approves_once(drt):  # noqa: F811
    request_id = request(drt)
    control_id = service.approve_compensating_control(drt, request_id, by=USER_C)
    row = drt.conn.execute("SELECT approved_by FROM compensating_control WHERE control_id = ?", (control_id,))
    assert row.fetchone()["approved_by"] == USER_C
    assert drt.store.get("compensating_control_request", request_id, "status").value == "approved"
    with refused("IC-2"):
        service.approve_compensating_control(drt, request_id, by=USER_C)
