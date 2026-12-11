import los.workflow.decision  # noqa: F401 - register delegation loader before the database fixture
from los.web.routes.compliance import _task_duty_advice
from tests.api.conftest import Api
from tests.api.test_decisions import APP
from tests.api.test_reviews import under_review
from tests.web.conftest import sign_in


def test_task_duty_advice_checks_exact_current_occurrence():
    deadline = {"deadline_id": 10, "deadline_rule_id": "DL-39", "trigger_event_id": 17, "status": "open", "class": "M"}
    item = {"status": "open", "kind": "respa_disclosure", "spec_id": "DL-39", "ref": "DL-39:17"}
    assert _task_duty_advice(item, {}, [deadline], []) == "deadline"
    assert _task_duty_advice(item, {}, [{**deadline, "trigger_event_id": 18}], []) == ""
    assert _task_duty_advice(item, {}, [{**deadline, "status": "met"}], []) == ""
    escalation = {"status": "open", "kind": "deadline_escalation", "spec_id": "DL-39", "ref": "10"}
    assert _task_duty_advice(escalation, {}, [deadline], []) == "deadline"
    assert _task_duty_advice(escalation, {}, [{**deadline, "deadline_id": 11}], []) == ""
    committee = {"status": "open", "kind": "committee_review", "ref": "7"}
    event = {"event_id": 7, "event_type": "EV-13"}
    assert _task_duty_advice(committee, {"status": "under_review"}, [], [event]) == "committee"
    assert _task_duty_advice(committee, {"status": "denied"}, [], [event]) == ""
    assert _task_duty_advice(committee, {"status": "under_review"}, [], []) == ""
    newer = {"event_id": 9, "event_type": "EV-13"}
    assert _task_duty_advice(committee, {"status": "under_review"}, [], [newer, event]) == ""
    scheduled = {"event_id": 8, "event_type": "committee_meeting_scheduled"}
    assert _task_duty_advice(committee, {"status": "under_review"}, [], [scheduled, event]) == ""


def test_task_duty_advice_real_committee_review_and_schedule(client, db_path, user_with):
    api = Api(client, db_path)
    under_review(api, db_path, decider="u-appr1")
    sign_in(client, user_with("compliance"))
    page = client.get(f"/applications/{APP}/tasks")
    assert page.status_code == 200
    assert "Schedule the credit review committee" in page.text
    assert f"/applications/{APP}/decision" in page.text
    response = api.post(f"/applications/{APP}/review/committee", {"meeting_date": "2027-05-15"}, "u-comp")
    assert response.status_code == 200, response.text
    page = client.get(f"/applications/{APP}/tasks")
    assert "The linked evidence is unavailable or no longer current" in page.text


def test_task_duty_advice_real_respa_referral(client, db_path, user_with):
    from tests.api.respa_fixture import attest_home

    api = Api(client, db_path)
    attest_home(api, APP, "s01-cr-1", "s01-cl-1", "s01-col-1", "u-officer", "2027-02-27")
    doc = api.post("/documents", {"document_type": "other", "source": "Fictional referral"}, "u-officer")
    assert doc.status_code == 200, doc.text
    body = {
        "credit_request_id": "s01-cr-1",
        "recipient_party_id": "s01-party-1",
        "provider_party_id": "inst-party-appraiser",
        "referral_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc.json()["document_id"],
        "relationship_evidence": "25 percent interest",
        "required_use": False,
        "referrer_type": "other",
    }
    result = api.post(f"/applications/{APP}/respa-referrals", body, "u-officer")
    assert result.status_code == 200, result.text
    sign_in(client, user_with("compliance"))
    page = client.get(f"/applications/{APP}/tasks")
    assert page.status_code == 200
    assert "Review the deadline and its evidence" in page.text


def test_task_duty_advice_real_daily_escalation(client, db_path, user_with):
    from datetime import date

    from los.operations import open_session
    from los.services.daily import run_daily
    from los.workflow.events import record_event
    from tests.services.test_daily import determine

    with open_session(db_path) as rt:
        determine(rt, "AR-06", APP, "regime_a")
        record_event(rt, APP, "EV-04", by="u-officer")
        run_daily(rt, date(2027, 3, 31))
    api = Api(client, db_path)
    tasks = api.get(f"/applications/{APP}/tasks", "u-officer").json()["items"]
    assert any(t["kind"] == "deadline_escalation" and t["spec_id"] == "DL-08" for t in tasks)
    sign_in(client, user_with("compliance"))
    page = client.get(f"/applications/{APP}/tasks")
    assert "Review the deadline and its evidence" in page.text
