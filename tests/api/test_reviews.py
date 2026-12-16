"""The credit review operations over HTTP, with no screen (DL-19 to DL-23)."""

import pytest

from tests.api.test_decisions import APP, APPR1, COMP, OFFICER, PARTY, UW1, notice_sent

REVIEW = f"/applications/{APP}/review"
LIST = ["Evaluator A", "Evaluator B", "Evaluator C"]


def under_review(api, db_path, decider=UW1):
    """An application with a denial, its notice received on 2027-04-05 and a timely request for review."""
    notice_sent(api, db_path, decider)
    api.post(f"/applications/{APP}/decision/notice-receipt", {"received_on": "2027-04-05"}, OFFICER)
    asked = api.post(REVIEW, {"received_on": "2027-04-20", "party_id": PARTY}, OFFICER)
    assert asked.status_code == 200, asked.text
    assert asked.json()["status"] == "under_review"


@pytest.mark.operation("reviews.request")
def test_a_request_for_a_review_needs_a_denial(api):
    refused = api.post(REVIEW, {"received_on": "2027-04-20"}, OFFICER)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "workflow"
    assert api.post("/applications/nothing/review", {"received_on": "2027-04-20"}, OFFICER).status_code == 404
    assert api.post(REVIEW, {"received_on": "next week"}, OFFICER).status_code == 422


@pytest.mark.operation("reviews.request")
def test_a_request_with_no_receipt_on_file_is_not_an_error(api, db_path):
    notice_sent(api, db_path)
    asked = api.post(REVIEW, {"received_on": "2027-04-20"}, OFFICER)
    assert asked.status_code == 200, asked.text
    assert asked.json()["timely"] is False
    assert asked.json()["status"] == "denied"
    assert asked.json()["party_id"] == PARTY
    refused = api.post(REVIEW, {"received_on": "2027-04-20", "party_id": "not-applicant"}, OFFICER)
    assert refused.status_code == 422


@pytest.mark.operation("reviews.request", "reviews.schedule_committee")
@pytest.mark.spec("DL-20")
def test_a_committee_date_inside_the_notice_period_is_refused(api, db_path):
    under_review(api, db_path)
    path = f"{REVIEW}/committee"
    refused = api.post(path, {"meeting_date": "2027-03-02"}, COMP)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "control"
    assert "DL-20" in refused.json()["error"]["spec_ids"]
    waived = api.post(path, {"meeting_date": "2027-03-02", "applicant_waived_notice": True}, COMP)
    assert waived.status_code == 403, waived.text
    later = api.post(path, {"meeting_date": "2027-05-15"}, COMP)
    assert later.status_code == 200, later.text
    assert later.json() == {"ok": True, "application_id": APP, "status": "under_review", "meeting_date": "2027-05-15"}


@pytest.mark.operation("reviews.schedule_committee")
def test_a_committee_needs_a_review_under_way(api):
    refused = api.post(f"{REVIEW}/committee", {"meeting_date": "2027-05-15"}, COMP)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "workflow"
    assert api.post("/applications/nothing/review/committee", {"meeting_date": "2027-05-15"}, COMP).status_code == 404


@pytest.mark.operation(
    "reviews.request_evaluation", "reviews.evaluator_list_sent", "reviews.evaluator_engaged", "reviews.request"
)
def test_the_independent_evaluation_steps(api, db_path):
    under_review(api, db_path)
    path = f"{REVIEW}/evaluation"
    assert api.post(path, {}, OFFICER).status_code == 200
    early = api.post(f"{path}/engaged", {"evaluator": LIST[0]}, OFFICER)
    assert early.status_code == 409
    assert early.json()["error"]["code"] == "workflow"
    short = api.post(f"{path}/list-sent", {"evaluators": LIST[:2]}, OFFICER)
    assert short.status_code == 422
    assert short.json()["error"]["code"] == "invalid_fact"
    sent = api.post(f"{path}/list-sent", {"evaluators": LIST}, OFFICER)
    assert sent.status_code == 200, sent.text
    assert sent.json()["evaluators"] == LIST
    stranger = api.post(f"{path}/engaged", {"evaluator": "Evaluator Z"}, OFFICER)
    assert stranger.status_code == 422
    engaged = api.post(f"{path}/engaged", {"evaluator": LIST[1]}, OFFICER)
    assert engaged.status_code == 200, engaged.text
    assert engaged.json()["evaluator"] == LIST[1]


@pytest.mark.operation("reviews.request_evaluation", "reviews.evaluator_list_sent", "reviews.evaluator_engaged")
def test_the_evaluation_needs_a_review_under_way(api):
    refused = api.post(f"{REVIEW}/evaluation", {}, OFFICER)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "workflow"
    assert api.post(f"{REVIEW}/evaluation/list-sent", {"evaluators": LIST[:2]}, OFFICER).status_code == 422
    assert api.post("/applications/nothing/review/evaluation", {}, OFFICER).status_code == 404
    assert api.post("/applications/nothing/review/evaluation/engaged", {"evaluator": "x"}, OFFICER).status_code == 404


@pytest.mark.operation("reviews.request", "reviews.committee_decision")
@pytest.mark.spec("079")
def test_the_committee_upholds_the_denial(api, db_path):
    under_review(api, db_path, APPR1)
    refused = api.post(f"{REVIEW}/decision", {"upheld": True}, APPR1)
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "invalid_fact"
    body = {"upheld": True, "reasons": ["credit_history"]}
    decider = api.post(f"{REVIEW}/decision", body, APPR1)
    assert (decider.status_code, decider.json()["error"]["code"]) == (403, "control")
    done = api.post(f"{REVIEW}/decision", body, "u-appr2")
    assert done.status_code == 200, done.text
    assert done.json()["status"] == "denied"
    assert done.json()["communication_ids"]


@pytest.mark.operation("reviews.request", "reviews.committee_decision")
def test_the_committee_reverses_the_denial(api, db_path):
    under_review(api, db_path)
    done = api.post(f"{REVIEW}/decision", {"upheld": False}, "u-appr2")
    assert done.status_code == 200, done.text
    assert done.json()["status"] == "underwriting"


@pytest.mark.operation("reviews.committee_decision")
def test_a_committee_decision_needs_a_review_under_way(api):
    refused = api.post(f"{REVIEW}/decision", {"upheld": False}, APPR1)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "workflow"
    assert api.post("/applications/nothing/review/decision", {"upheld": False}, APPR1).status_code == 404


@pytest.mark.operation("reviews.record_committee_meeting")
def test_actual_committee_meeting_replaces_scheduled_projection(api, db_path):
    from tests.api.test_rdd_escrow_evidence import clock, document, fact
    from tests.api.test_reports import sql

    under_review(api, db_path)
    assert api.post(f"{REVIEW}/committee", {"meeting_date": "2027-05-15"}, COMP).status_code == 200

    def deadline():
        return sql(
            api,
            "SELECT due_at,note FROM deadline WHERE application_id=? AND deadline_rule_id='DL-21' AND class='M'",
            (APP,),
            fetch=True,
        )[0]

    assert deadline()[0] == "2027-06-14"
    assert "actual meeting evidence needs review" in deadline()[1]
    clock(api, "2027-05-13T10:00:00-05:00")
    doc = document(api, app=APP)
    path = f"{REVIEW}/committee/meeting"
    body = {"meeting_date": "2027-05-10", "document_id": doc}
    assert api.post(path, body, OFFICER).status_code == 403
    assert api.post(path, {**body, "document_id": "missing"}, COMP).status_code == 422
    assert api.post(path, {**body, "meeting_date": "2027-05-14"}, COMP).status_code == 422
    response = api.post(path, body, COMP)
    assert response.status_code == 200, response.text
    assert deadline()[0] == "2027-06-09"
    assert "actual meeting evidence needs review" not in deadline()[1]
    assert api.post(path, body, COMP).status_code == 403
    assert fact(api, "document", doc, {"hash": "b" * 64}, change_reason="Correct the source digest").status_code == 200
    # A changed document cannot keep supporting the actual date.
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.test_rdd_retention_committee import at

    rt = open_runtime(api.db, clock=FixedClock(at(2027, 5, 13)))
    try:
        from los.deadlines.engine import sync

        sync(rt, APP)
    finally:
        close_runtime(rt)
    assert deadline()[0] is None
    assert "meeting evidence needs review" in deadline()[1]
    denied = api.post(f"{REVIEW}/decision", {"upheld": False}, "u-appr2")
    assert denied.status_code == 403 and "meeting evidence needs review" in denied.text


def test_creditor_denial_proves_only_its_linked_nonconsummation(api, db_path):
    from dataclasses import replace

    from los.deadlines.engine import creditor_nonconsummation_proved
    from los.runtime import close_runtime
    from los.workflow.events import events_of
    from tests.api.test_decisions import runtime

    notice_sent(api, db_path)
    rt = runtime(db_path)
    try:
        event = events_of(rt, APP, "will_not_consummate")[0]
        assert creditor_nonconsummation_proved(rt, event)
        assert not creditor_nonconsummation_proved(rt, replace(event, recorded_by="other"))
        assert not creditor_nonconsummation_proved(
            rt, replace(event, payload={**event.payload, "source_transition_event_id": 999999})
        )
        assert not creditor_nonconsummation_proved(
            rt, replace(event, payload={**event.payload, "final_action": "withdrawn"})
        )
    finally:
        close_runtime(rt)
