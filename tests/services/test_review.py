"""Credit review services: the request window, the committee, the evaluator steps (DL-19 to DL-23, 079)."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of
from los.errors import ControlError, FactError, WorkflowError
from los.notices.send import record_receipt, send_notice
from los.services import review
from los.workflow.events import events_of
from los.workflow.states import status_of, transition
from los.workflow.tasks import tasks_of
from tests.review_evidence import notice_received

pytestmark = pytest.mark.spec("079")

APP = "APP1"
USER = "u-appr1"


def put(rt, entity, entity_id, attribute, value):
    rt.store.set(entity, entity_id, attribute, value, source="seed", collected_by="u1", change_reason="test")


@pytest.fixture
def denied(rt):
    """An application that the institution denied. The applicant received the notice on 2027-04-05."""
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, now))
    rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (now,))
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP1', ?, 'P1', ?, 'u1')",
        (APP, now),
    )
    rt.store.set("application", APP, "status", "underwriting", source="system_derived", collected_by="u1")
    transition(rt, APP, "denied", by=USER, reason="test")
    received = datetime(2027, 4, 5, 12, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))
    notice_received(rt, APP, "P1", received, by=USER)
    return rt


def to_review(rt):
    assert review.request_review(rt, APP, date(2027, 5, 5), by=USER).timely


def due(rt, rule_id):
    return [d.due_at for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id and d.cls == "M"]


@pytest.mark.spec("AT-16")
def test_a_request_on_the_last_day_is_timely_and_moves_the_state(denied):
    result = review.request_review(denied, APP, date(2027, 5, 5), by=USER)
    assert result.timely
    assert status_of(denied, APP) == "under_review"
    assert len(events_of(denied, APP, "EV-13")) == 1
    assert [t.kind for t in tasks_of(denied, APP)] == ["committee_review"]


@pytest.mark.spec("AT-16")
def test_a_request_one_day_late_is_logged_and_moves_nothing(denied):
    result = review.request_review(denied, APP, date(2027, 5, 6), by=USER)
    assert not result.timely
    assert "2027-05-05" in result.reason
    assert status_of(denied, APP) == "denied"
    assert events_of(denied, APP, "EV-13") == []
    assert len(events_of(denied, APP, "review_request_out_of_time")) == 1
    assert tasks_of(denied, APP) == []


def test_a_request_needs_a_denied_application(denied):
    transition(denied, APP, "under_review", by=USER)
    with pytest.raises(WorkflowError):
        review.request_review(denied, APP, date(2027, 5, 5), by=USER)


def test_review_request_uses_the_applicants_own_receipt(denied):
    now = denied.clock.now().isoformat()
    denied.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P2', ?, 'u1')", (now,))
    denied.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP2', ?, 'P2', ?, 'u1')",
        (APP, now),
    )
    put(denied, "application_party", "AP1", "liability", "primary")
    put(denied, "application_party", "AP2", "liability", "primary")
    existing = denied.conn.execute("SELECT * FROM communication WHERE template_id = 'N-01'").fetchone()
    (copy,) = send_notice(
        denied,
        APP,
        "N-01",
        recipient_party_ids=["P2"],
        method="us_mail",
        by=USER,
        data=json.loads(existing["data_snapshot"]),
        sent_at=datetime.fromisoformat(existing["sent_at"]),
        event_details={"decision_id": f"{APP}-review-decision", "decision": "deny"},
    )
    record_receipt(denied, copy, datetime(2027, 4, 10, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)), "actual", by=USER)
    result = review.request_review(denied, APP, date(2027, 5, 8), by=USER, party_id="P2")
    assert result.timely and result.party_id == "P2"
    (event,) = events_of(denied, APP, "EV-13")
    assert event.payload["party_id"] == "P2"
    assert event.payload["decision_id"] == f"{APP}-review-decision"
    assert event.payload["communication_id"] == copy


def test_review_refuses_only_when_all_affected_requests_are_excluded(denied):
    now = denied.clock.now().isoformat()
    denied.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R1', ?, ?, 'u1')", (APP, now)
    )
    put(denied, "credit_request", "R1", "fca_lending_authority", "rural_home_613_3030")
    with pytest.raises(WorkflowError, match="outside FCA Subpart D"):
        review.request_review(denied, APP, date(2027, 5, 5), by=USER)
    denied.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R2', ?, ?, 'u1')", (APP, now)
    )
    assert review.request_review(denied, APP, date(2027, 5, 5), by=USER).timely


@pytest.mark.spec("AT-17")
def test_the_meeting_sets_the_notice_and_decision_dates(denied):
    to_review(denied)
    review.schedule_committee(denied, APP, date(2027, 6, 1), by=USER)
    assert due(denied, "DL-20") == [date(2027, 5, 17)]
    assert due(denied, "DL-21") == [date(2027, 7, 1)]


def test_a_meeting_with_too_little_notice_is_refused(denied):
    to_review(denied)  # the clock is 2027-03-01 and the notice period is 15 days
    with pytest.raises(ControlError, match="less than 15 days"):
        review.schedule_committee(denied, APP, date(2027, 3, 15), by=USER)
    assert events_of(denied, APP, "committee_meeting_scheduled") == []
    with pytest.raises(ControlError, match="less than 15 days"):
        review.schedule_committee(denied, APP, date(2027, 3, 15), by=USER, applicant_waived_notice=True)
    review.schedule_committee(denied, APP, date(2027, 3, 16), by=USER)


def test_the_meeting_needs_the_state_under_review(denied):
    with pytest.raises(WorkflowError):
        review.schedule_committee(denied, APP, date(2027, 6, 1), by=USER)


def test_the_committee_notice_meets_dl20(denied):
    to_review(denied)
    review.schedule_committee(denied, APP, date(2027, 6, 1), by=USER)
    review.record_committee_notice_sent(denied, APP, by=USER)
    statuses = [d.status for d in deadlines_of(denied, APP) if d.deadline_rule_id == "DL-20"]
    assert statuses == ["met"]


def test_the_evaluator_steps_run_in_order(denied):
    to_review(denied)
    denied.clock.set(datetime(2027, 5, 6, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
    review.request_independent_evaluation(denied, APP, by=USER)
    assert due(denied, "DL-22")
    with pytest.raises(FactError):
        review.evaluator_list_sent(denied, APP, ["A", "B"], by=USER)
    with pytest.raises(WorkflowError):
        review.evaluator_engaged(denied, APP, "A", by=USER)
    sent = review.evaluator_list_sent(denied, APP, ["A", "B", "C"], by=USER)
    assert not due(denied, "DL-23")
    receipt = review.evaluator_list_received(denied, APP, sent.event_id, "P1", date(2027, 5, 6), "receipt", by=USER)
    assert due(denied, "DL-23")
    with pytest.raises(FactError):
        review.evaluator_engaged(denied, APP, "Z", by=USER)
    review.evaluator_engaged(denied, APP, "B", by=USER)
    (deadline,) = [d for d in deadlines_of(denied, APP) if d.deadline_rule_id == "DL-23"]
    assert deadline.status == "open" and deadline.trigger_event_id == receipt.event_id
    review.evaluation_contract_entered(
        denied, APP, deadline.deadline_id, "B", date(2027, 5, 6), "contract", True, by=USER
    )
    assert [d.status for d in deadlines_of(denied, APP) if d.deadline_rule_id == "DL-23"] == ["met"]


def test_an_upheld_denial_goes_back_to_denied_and_sends_n09(denied):
    to_review(denied)
    ids = review.committee_decision(denied, APP, True, ["credit_history"], by=USER)
    assert len(ids) == 1
    assert status_of(denied, APP) == "denied"
    text = denied.conn.execute("SELECT content FROM communication WHERE template_id = 'N-09'").fetchone()["content"]
    assert "Denial upheld" in text
    assert tasks_of(denied, APP) == []
    assert len(events_of(denied, APP, "committee_decision_made")) == 1


@pytest.mark.spec("DL-21", "N-09")
def test_committee_decision_event_preserves_rank_and_actor(denied):
    to_review(denied)
    review.committee_decision(denied, APP, True, ["credit_history", "repayment_capacity"], by=USER)
    event = events_of(denied, APP, "committee_decision_made")[0]
    assert event.payload["decided_by"] == [USER]
    assert [(item["rank"], item["code"]) for item in event.payload["reasons"]] == [
        (1, "credit_history"),
        (2, "repayment_capacity"),
    ]


def test_an_upheld_denial_needs_a_reason(denied):
    to_review(denied)
    with pytest.raises(FactError):
        review.committee_decision(denied, APP, True, [], by=USER)
    assert status_of(denied, APP) == "under_review"


def test_a_reversal_goes_to_underwriting_and_keeps_the_first_action_taken(denied):
    first = denied.store.get("application", APP, "action_taken")
    first_date = denied.store.get("application", APP, "action_taken_date")
    to_review(denied)
    review.committee_decision(denied, APP, False, [], by=USER)
    assert status_of(denied, APP) == "underwriting"
    assert denied.store.get("application", APP, "action_taken").fact_id == first.fact_id
    assert denied.store.get("application", APP, "action_taken_date").value == first_date.value
    text = denied.conn.execute("SELECT content FROM communication WHERE template_id = 'N-09'").fetchone()["content"]
    assert "Denial reversed" in text


def test_evaluator_list_scope_does_not_reuse_a_prior_review_request(denied):
    from los.workflow.events import record_event

    to_review(denied)
    denied.clock.set(datetime(2027, 5, 6, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
    review.request_independent_evaluation(denied, APP, by=USER)
    record_event(denied, APP, "EV-13", by=USER, payload={"party_id": "P1"})
    sent = review.evaluator_list_sent(denied, APP, ["A", "B", "C"], by=USER)
    assert review.evaluator_list_scope(denied, APP, sent) is None
    with pytest.raises(FactError):
        review.evaluator_list_received(denied, APP, sent.event_id, "P1", date(2027, 5, 6), "receipt", by=USER)


def test_committee_decision_cannot_precede_the_scheduled_meeting(denied):
    to_review(denied)
    denied.clock.set(datetime(2027, 5, 6, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
    review.schedule_committee(denied, APP, date(2027, 6, 1), by=USER)
    with pytest.raises(ControlError, match="before the committee meeting"):
        review.committee_decision(
            denied,
            APP,
            False,
            [],
            by=USER,
            sent_at=datetime(2027, 5, 31, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
        )
    assert status_of(denied, APP) == "under_review"
    assert not events_of(denied, APP, "committee_decision_made")
    assert not denied.conn.execute("SELECT 1 FROM communication WHERE template_id = 'N-09'").fetchone()
    review.committee_decision(
        denied,
        APP,
        False,
        [],
        by=USER,
        sent_at=datetime(2027, 6, 1, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
    )
    assert status_of(denied, APP) == "underwriting"


def test_prior_review_meeting_does_not_bind_a_new_review(denied):
    from los.workflow.events import record_event

    to_review(denied)
    denied.clock.set(datetime(2027, 5, 6, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
    review.schedule_committee(denied, APP, date(2027, 6, 1), by=USER)
    record_event(denied, APP, "EV-13", by=USER, payload={"party_id": "P1"})
    review.committee_decision(denied, APP, False, [], by=USER)
    assert status_of(denied, APP) == "underwriting"
