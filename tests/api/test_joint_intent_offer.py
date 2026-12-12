"""Joint intent is an offer prerequisite, not a bar to denial."""

import pytest

from tests.api.test_decisions import (
    APP,
    COMP,
    OFFICER,
    REQUEST,
    TERMS,
    UW1,
    UW2,
    deny,
    determine,
    prepare,
    set_fact,
    set_status,
)
from tests.organization_support import assign_office_api


def add_joint_applicant(api, db_path):
    response = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {"party_kind": "individual", "legal_name": "Casey Example", "tax_id": "000-00-9090"},
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert response.status_code == 200, response.text
    party = response.json()["party_id"]
    set_fact(db_path, "party", party, "identity_verification", {"method": "id", "result": "verified"})
    set_fact(db_path, "party", party, "alert_status", "none")
    restore_joint_prerequisites(api, db_path)
    return party


def restore_joint_prerequisites(api, db_path):
    from tests.api.test_reports import sql

    sql(
        api,
        "UPDATE determination SET superseded_at = ? WHERE rule_id IN "
        "('AR-10', 'AR-11', 'AR-12', 'AR-15', 'AR-13', 'AR-17') AND superseded_at IS NULL",
        ("2027-03-01",),
    )
    determine(db_path, "AR-10", "farmer_rancher_aquatic")
    determine(db_path, "AR-11", "full_time")
    determine(db_path, "AR-12", "in_territory", record_on_file=True)
    determine(db_path, "AR-15", "within_limit")
    determine(db_path, "AR-13", "not_real_estate", subject="s01-cl-1")
    determine(db_path, "AR-17", "not_required")


def ready_joint_offer(api, db_path):
    set_status(db_path, "underwriting")
    prepare(db_path, g03=True)
    assign_office_api(api, APP)


@pytest.mark.operation("decisions.record")
@pytest.mark.spec("055", "G-03")
def test_joint_offer_without_joint_evidence_is_blocked(api, db_path):
    ready_joint_offer(api, db_path)
    add_joint_applicant(api, db_path)
    response = api.post(
        f"/applications/{APP}/decision",
        {"decision": "approve", "risk_rating": 7, "approved_terms": {REQUEST: TERMS}},
        UW1,
    )
    assert response.status_code == 409, response.text
    blockers = response.json()["error"]["blockers"]
    assert any(item["code"] == "G03_JOINT_INTENT_MISSING" and "joint" in item["text"].lower() for item in blockers), (
        blockers
    )
    assert api.get(f"/applications/{APP}/decision", UW1).status_code == 404


@pytest.mark.operation("decisions.record")
def test_joint_single_applicant_offer_remains_available(api, db_path):
    from tests.api.test_t12_atr import record_atr_for_offer

    ready_joint_offer(api, db_path)
    record_atr_for_offer(api, TERMS)
    restore_joint_prerequisites(api, db_path)
    response = api.post(
        f"/applications/{APP}/decision",
        {"decision": "approve", "risk_rating": 7, "approved_terms": {REQUEST: TERMS}},
        UW1,
    )
    assert response.status_code == 200, response.text


@pytest.mark.operation("decisions.record", "decisions.confirm_reasons", "decisions.send_notice")
def test_joint_denial_and_notice_do_not_require_joint_intent(api, db_path):
    ready_joint_offer(api, db_path)
    add_joint_applicant(api, db_path)
    decision = deny(api)
    assert decision.status_code == 200, decision.text
    decision_id = decision.json()["decision_id"]
    confirmed = api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2)
    assert confirmed.status_code == 200, confirmed.text
    notice = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert notice.status_code == 200, notice.text


@pytest.mark.operation("decisions.record", "determinations.request_override", "determinations.approve_override")
@pytest.mark.spec("AT-25")
def test_joint_late_exception_is_demo_only_and_reviewer_approved(api, db_path):
    import json

    from tests.api.test_t12_atr import record_atr_for_offer

    ready_joint_offer(api, db_path)
    second = add_joint_applicant(api, db_path)
    offer = {"decision": "approve", "risk_rating": 7, "approved_terms": {REQUEST: TERMS}}
    evidence = {
        "method": "signed_joint_application_form",
        "date": "2027-02-27",
        "applicant_party_ids": ["s01-party-1", second],
        "reference": "late joint application",
    }
    recorded = api.post(
        f"/entities/application/{APP}/facts",
        {"values": {"joint_intent_evidence": json.dumps(evidence)}, "source": "document"},
        OFFICER,
    )
    assert recorded.status_code == 200, recorded.text
    record_atr_for_offer(api, TERMS, parties=("s01-party-1", second))
    restore_joint_prerequisites(api, db_path)
    blocked = api.post(f"/applications/{APP}/decision", offer, UW1)
    assert blocked.status_code == 409 and "G03_JOINT_INTENT_LATE" in blocked.text
    run = api.post(f"/applications/{APP}/determinations/run", {}, OFFICER)
    assert run.status_code == 200, run.text
    rules = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    item = next(i for i in rules if i["rule_id"] == "G-03")
    assert item["outcome"] == "late_joint_intent"
    invalid = api.post(
        f"/determinations/{item['determination_id']}/override",
        {"outcome": "joint_intent_proved", "reason": "Not proof."},
        OFFICER,
    )
    assert invalid.status_code != 200
    proposed = api.post(
        f"/determinations/{item['determination_id']}/override",
        {"outcome": "late_demo_exception", "reason": "Documented demo exception."},
        OFFICER,
    )
    assert proposed.status_code == 200, proposed.text
    same = api.post(f"/overrides/{proposed.json()['override_id']}/approve", {}, OFFICER)
    assert same.status_code == 403
    approved = api.post(f"/overrides/{proposed.json()['override_id']}/approve", {}, "u-appr1")
    assert approved.status_code == 200, approved.text
    detail = api.get(f"/determinations/{item['determination_id']}", OFFICER).json()
    assert detail["outcome"] == "late_joint_intent" and detail["effective_outcome"] == "late_demo_exception"
    restore_joint_prerequisites(api, db_path)
    allowed = api.post(f"/applications/{APP}/decision", offer, UW1)
    assert allowed.status_code == 200, allowed.text
    events = api.get(f"/applications/{APP}/events", OFFICER).json()["items"]
    decision_event = next(event for event in events if event["event_type"] == "EV-10")
    assert decision_event["payload"]["joint_intent_demo_override_id"] == proposed.json()["override_id"]
    gate = api.get(f"/applications/{APP}/gates/G-05", OFFICER)
    assert gate.status_code == 200 and "G05_JOINT_INTENT" in gate.text


@pytest.mark.operation("decisions.record", "facts.record")
def test_joint_late_capture_of_application_day_proof_allows_offer(api, db_path):
    import json

    from tests.api.test_t12_atr import record_atr_for_offer

    ready_joint_offer(api, db_path)
    second = add_joint_applicant(api, db_path)
    evidence = {
        "method": "signed_joint_application_form",
        "date": "2027-02-26",
        "applicant_party_ids": ["s01-party-1", second],
        "reference": "original application",
    }
    recorded = api.post(
        f"/entities/application/{APP}/facts",
        {"values": {"joint_intent_evidence": json.dumps(evidence)}, "source": "document"},
        OFFICER,
    )
    assert recorded.status_code == 200, recorded.text
    record_atr_for_offer(api, TERMS, parties=("s01-party-1", second))
    restore_joint_prerequisites(api, db_path)
    allowed = api.post(
        f"/applications/{APP}/decision",
        {"decision": "approve", "risk_rating": 7, "approved_terms": {REQUEST: TERMS}},
        UW1,
    )
    assert allowed.status_code == 200, allowed.text
    events = api.get(f"/applications/{APP}/events", OFFICER).json()["items"]
    decision = next(event for event in events if event["event_type"] == "EV-10")
    assert "joint_intent_demo_override_id" not in decision["payload"]


def test_combined_counteroffer_notice_resolves_its_notice_clock(api, db_path):
    from dataclasses import replace
    from datetime import timedelta

    from los.deadlines.engine import deadlines_of
    from los.deadlines.notice_clocks import combined_counteroffer_notice
    from los.runtime import close_runtime
    from los.workflow.events import events_of
    from tests.api.test_decisions import runtime
    from tests.api.test_t12_atr import record_atr_for_offer

    ready_joint_offer(api, db_path)
    record_atr_for_offer(api, TERMS)
    restore_joint_prerequisites(api, db_path)
    offered = api.post(
        f"/applications/{APP}/decision",
        {
            "decision": "counteroffer",
            "risk_rating": 7,
            "reasons": ["repayment_capacity"],
            "counteroffer_terms": {REQUEST: TERMS},
            "counteroffer_expires_at": "2027-03-31",
        },
        UW1,
    )
    assert offered.status_code == 200, offered.text
    decision_id = offered.json()["decision_id"]
    confirmed = api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2)
    assert confirmed.status_code == 200, confirmed.text
    notice = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert notice.status_code == 200, notice.text
    rt = runtime(db_path)
    try:
        (row,) = [r for r in deadlines_of(rt, APP) if r.deadline_rule_id == "DL-10" and r.cls == "M"]
        assert row.status == "met"
        (trigger,) = events_of(rt, APP, "counteroffer_notified")
        later = replace(trigger, occurred_at=trigger.occurred_at + timedelta(seconds=2))
        assert combined_counteroffer_notice(rt, APP, later) is not None
        wrong = replace(trigger, payload={**trigger.payload, "communication_ids": ["unrelated"]})
        assert combined_counteroffer_notice(rt, APP, wrong) is None
    finally:
        close_runtime(rt)

    retry = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert retry.status_code == 200, retry.text
    rt = runtime(db_path)
    try:
        triggers = events_of(rt, APP, "counteroffer_notified")
        assert len(triggers) == 2
        assert combined_counteroffer_notice(rt, APP, triggers[1]) is not None
    finally:
        close_runtime(rt)


def test_unanswered_incompleteness_cure_is_not_a_lender_violation(api, db_path):
    from los.reports.regimes import regime_statuses
    from los.runtime import close_runtime
    from tests.api.test_decisions import runtime
    from tests.api.test_notices_fees import daily, make_incomplete, rows_of, send

    make_incomplete(api, ["Tax return"])
    assert send(api, "N-02").status_code == 200
    assert daily(api, "2027-04-01") == [APP]
    assert any(row.status == "missed" for row in rows_of(api, "DL-09a"))
    rt = runtime(db_path)
    try:
        ecoa = next(row for row in regime_statuses(rt, APP) if row.regime_id == "ecoa")
        assert not any(reason.rule == "DL-09a" and reason.mark == "out_of_compliance" for reason in ecoa.reasons)
    finally:
        close_runtime(rt)


def test_deficient_legacy_notice_window_does_not_close_incomplete_application(api):
    from los.notices import content
    from los.notices.send import send_notice
    from los.operations import open_session
    from los.workflow.events import events_of
    from tests.api.test_notices_fees import daily, make_incomplete

    make_incomplete(api, ["Tax return"])
    with open_session(api.db) as rt:
        data = content.n02_data(rt, APP)
        data["items_needed"] = []
        send_notice(rt, APP, "N-02", recipient_party_ids=["s01-party-1"], method="us_mail", by=OFFICER, data=data)
        event = events_of(rt, APP, "notice_sent:N-02")[-1]
        rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status, "
            "satisfied_by_event_id, class, note, created_at) VALUES "
            "(?, 'DL-09a', ?, ?, '2027-03-31', 'open', NULL, 'M', '', ?)",
            (APP, event.event_id, APP, rt.clock.now().isoformat()),
        )
    assert daily(api, "2027-04-01") == []
    assert api.get(f"/applications/{APP}", OFFICER).json()["status"] == "incomplete"
