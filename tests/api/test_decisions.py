"""The underwriting, decision and notice operations over HTTP, with no screen."""

import csv
import json
from pathlib import Path

import pytest

from los.clock import FixedClock
from los.db.connection import connect
from los.monitoring import record as record_monitoring
from los.notices.send import recipients_of
from los.runtime import close_runtime, open_runtime
from tests.api.conftest import NOW, REFERENCE_DIR

APP = "s01-app-1"
REQUEST = "s01-cr-1"
PARTY = "s01-party-1"
OFFICER, UW1, UW2, APPR1 = "u-officer", "u-uw1", "u-uw2", "u-appr1"
COMP, CLOSER = "u-comp", "u-closer"
TERMS = {
    "amount": "200000.00",
    "rate": "5.250",
    "maturity_date": "2057-03-01",
    "first_payment_date": "2027-04-01",
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "1100.00",
}


def runtime(db_path):
    return open_runtime(db_path, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)


def set_fact(db_path, entity, entity_id, attribute, value, source="system_derived"):
    rt = runtime(db_path)
    try:
        rt.store.set(entity, entity_id, attribute, value, source=source, collected_by="setup", change_reason="test")
    finally:
        close_runtime(rt)


def set_status(db_path, status):
    set_fact(db_path, "application", APP, "status", status)


def determine(db_path, rule_id, outcome, subject=APP, **details):
    conn = connect(db_path)
    try:
        conn.execute(
            "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
            (NOW.isoformat(), rule_id, subject),
        )
        conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " evaluated_at) VALUES (?, '1', 'x', ?, ?, ?, ?)",
            (rule_id, subject, outcome, json.dumps(details), NOW.isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def prepare(db_path, *, g03=False):
    """Set what a notice needs: the creditor address and the AR-17 outcome. With `g03`, also what gate G-03 reads."""
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT INTO parameter (parameter, scope, value, type, unit, effective_from, mark, source, decision,"
            " approved_by, approved_at) VALUES ('institution_address', 'institution', ?, 'Text', '', '2026-01-01',"
            " 'P', 'test', '', 'u2', ?)",
            ("100 Example Road, Sampletown, ST 00000", NOW.isoformat()),
        )
        conn.commit()
    finally:
        conn.close()
    determine(db_path, "AR-17", "not_required")
    if g03:
        determine(db_path, "AR-10", "farmer_rancher_aquatic")
        determine(db_path, "AR-11", "full_time")
        determine(db_path, "AR-12", "in_territory", record_on_file=True)
        determine(db_path, "AR-15", "within_limit")
        determine(db_path, "AR-13", "not_real_estate", subject="s01-cl-1")
        set_fact(db_path, "party", PARTY, "identity_verification", {"method": "id", "result": "verified"})
        set_fact(db_path, "party", PARTY, "alert_status", "none")


def deny(api, user=UW1, reasons=("repayment_capacity",)):
    return api.post(
        f"/applications/{APP}/decision", {"decision": "deny", "risk_rating": 7, "reasons": list(reasons)}, user
    )


def ready_for_notice(api, db_path, decider=UW1):
    """An application that is denied, with its reasons confirmed by a second user and AR-17 decided."""
    set_status(db_path, "underwriting")
    prepare(db_path)
    decided = deny(api, decider)
    assert decided.status_code == 200, decided.text
    decision_id = decided.json()["decision_id"]
    confirmed = api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2)
    assert confirmed.status_code == 200, confirmed.text
    return decision_id


def notice_sent(api, db_path, decider=UW1):
    decision_id = ready_for_notice(api, db_path, decider)
    sent = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert sent.status_code == 200, sent.text
    return decision_id


# -- gates.check ------------------------------------------------------------------------------------


@pytest.mark.operation("gates.check")
def test_gate_g03_lists_blockers_with_specification_ids(api):
    response = api.get(f"/applications/{APP}/gates/G-03", OFFICER)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["gate_id"] == "G-03"
    assert result["passed"] is False
    assert result["blockers"]
    assert all(blocker["spec_id"] and blocker["code"] and blocker["text"] for blocker in result["blockers"])
    assert "G03_STATUS" in {blocker["code"] for blocker in result["blockers"]}


@pytest.mark.operation("gates.check")
def test_gate_check_refusals(api):
    assert api.get(f"/applications/{APP}/gates/G-99", OFFICER).status_code == 404
    assert api.get("/applications/nothing/gates/G-03", OFFICER).status_code == 404
    missing = api.get(f"/applications/{APP}/gates/G-04", OFFICER)
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "bad_request"
    assert api.get(f"/applications/{APP}/gates/G-05", OFFICER, consummation_date="soon").status_code == 400


# -- underwriting -----------------------------------------------------------------------------------


@pytest.mark.operation("underwriting.get", "underwriting.record_standards", "underwriting.add_exception")
def test_standards_and_an_exception_are_on_file(api):
    path = f"/applications/{APP}/underwriting"
    assert api.get(path, UW1).json()["standards"] == []
    standards = [
        {"standard": "dscr", "measured": "1.05", "threshold": "1.25", "met": False},
        {"standard": "ltv", "measured": "70", "threshold": "80", "met": True},
    ]
    recorded = api.post(f"{path}/standards", {"standards": standards}, UW1)
    assert recorded.status_code == 200, recorded.text
    assert recorded.json()["count"] == 2
    added = api.post(f"{path}/exceptions", {"standard": "dscr", "compensating_factors": "Large cash reserve."}, UW1)
    assert added.status_code == 200, added.text
    assert added.json()["exception_id"]
    found = api.get(path, APPR1).json()
    assert [(item["standard"], item["met"]) for item in found["standards"]] == [("dscr", False), ("ltv", True)]
    assert found["exceptions"] == [{"standard": "dscr", "compensating_factors": "Large cash reserve."}]
    assert found["monitoring_information"] == "held apart from the credit file"


@pytest.mark.operation("underwriting.get", "underwriting.record_standards", "underwriting.add_exception")
def test_underwriting_refusals(api):
    path = f"/applications/{APP}/underwriting"
    assert api.get(path, OFFICER).json()["error"]["code"] == "role"
    assert api.post(f"{path}/standards", {"standards": []}, OFFICER).status_code == 403
    bad = api.post(f"{path}/standards", {"standards": [{"standard": "ltv", "met": "yes"}]}, UW1)
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_fact"
    api.post(f"{path}/standards", {"standards": [{"standard": "ltv", "met": True}]}, UW1)
    met = api.post(f"{path}/exceptions", {"standard": "ltv", "compensating_factors": "None needed."}, UW1)
    assert met.status_code == 422
    assert api.get("/applications/nothing/underwriting", UW1).status_code == 404


# -- the decision -----------------------------------------------------------------------------------


@pytest.mark.operation("decisions.record", "decisions.get")
def test_a_denial_is_recorded_and_read_back(api, db_path):
    set_status(db_path, "underwriting")
    decided = deny(api)
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "denied"
    found = api.get(f"/applications/{APP}/decision", OFFICER)
    assert found.status_code == 200, found.text
    body = found.json()
    assert body["decision_id"] == decided.json()["decision_id"]
    assert body["decision"] == "deny"
    assert body["decided_by"] == [UW1]
    assert body["reasons"] == [{"rank": 1, "code": "repayment_capacity"}]
    assert body["reasons_reviewed_by"] == []
    assert body["notice"]["sent"] is False
    assert body["monitoring_information"] == "held apart from the credit file"


def pulled_report(api, tax_id):
    """Add a person to the application and get a report of the fictional bureau. Return the report and score IDs."""
    body = {
        "party": {"party_kind": "individual", "legal_name": "Casey Testfield", "tax_id": tax_id},
        "role": "co_applicant",
        "liability": "primary",
        "signs_note": True,
    }
    added = api.post(f"/applications/{APP}/parties", body, OFFICER)
    assert added.status_code == 200, added.text
    pull = {"permissible_purpose": "credit_transaction", "application_id": APP}
    pulled = api.post(f"/parties/{added.json()['party_id']}/credit-reports/pull", pull, OFFICER)
    assert pulled.status_code == 200, pulled.text
    return pulled.json()["credit_report_id"], pulled.json()["credit_score_id"]


@pytest.mark.operation("decisions.record", "decisions.get")
@pytest.mark.spec("173", "AR-17")
def test_a_decision_records_the_credit_reports_that_it_used(api, db_path):
    pulled_report(api, "000-00-0720")
    report_id, score_id = pulled_report(api, "000-00-0655")
    set_status(db_path, "underwriting")
    body = {"decision": "deny", "risk_rating": 7, "reasons": ["credit_history"]}
    unknown = api.post(f"/applications/{APP}/decision", {**body, "credit_report_ids": ["nothing"]}, UW1)
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (422, "invalid_fact")
    decided = api.post(
        f"/applications/{APP}/decision",
        {**body, "credit_report_ids": [report_id], "credit_score_ids_by_report": {report_id: [score_id]}},
        UW1,
    )
    assert decided.status_code == 200, decided.text
    found = api.get(f"/applications/{APP}/decision", UW1).json()
    assert found["credit_reports_used"] == [
        {
            "credit_report_id": report_id,
            "credit_score_ids": [score_id],
            "report_use_named": True,
            "score_use_complete": True,
        }
    ]


@pytest.mark.operation(
    "decisions.record", "notices.preview", "notices.send", "notices.communication", "notices.record_receipt"
)
@pytest.mark.spec("173", "AR-17", "N-01")
def test_adverse_notice_previews_and_receipts_follow_each_consumer(api, db_path):
    prepare(db_path)
    report1, score1 = pulled_report(api, "000-00-0720")
    report2, score2 = pulled_report(api, "000-00-0655")
    conn = connect(db_path)
    try:
        owners = [
            conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (item,)).fetchone()[0]
            for item in (report1, report2)
        ]
    finally:
        conn.close()
    set_fact(db_path, "credit_report", report2, "used_in_decision", True)
    set_status(db_path, "underwriting")
    decided = api.post(
        f"/applications/{APP}/decision",
        {
            "decision": "deny",
            "risk_rating": 7,
            "reasons": ["credit_history"],
            "credit_report_ids": [report1],
            "credit_score_ids_by_report": {report1: [score1], report2: [score2]},
        },
        UW1,
    )
    assert decided.status_code == 200, decided.text
    decision_id = decided.json()["decision_id"]
    confirmed = api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2)
    assert confirmed.status_code == 200, confirmed.text
    previews = [
        api.get(f"/applications/{APP}/notices/N-01/preview", OFFICER, recipient_party_id=owner) for owner in owners
    ]
    assert all(result.status_code == 200 for result in previews), [result.text for result in previews]
    assert "Credit score: 720" in previews[0].json()["text"] and "Credit score: 655" not in previews[0].json()["text"]
    assert "Credit score: 655" in previews[1].json()["text"] and "Credit score: 720" not in previews[1].json()["text"]
    rt = runtime(db_path)
    try:
        designated = recipients_of(rt, APP)[0]
    finally:
        close_runtime(rt)
    sent = api.post(
        f"/applications/{APP}/notices/N-01/send", {"method": "us_mail", "recipient_party_id": designated}, OFFICER
    )
    assert sent.status_code == 200, sent.text
    rows = [api.get(f"/communications/{item}", OFFICER).json() for item in sent.json()["communication_ids"]]
    for owner, preview in zip(owners, previews, strict=True):
        row = next(item for item in rows if item["recipient_party_id"] == owner)
        assert row["content"] == preview.json()["text"]
        assert row["is_copy"] is (owner != designated)
        receipt = api.post(
            f"/communications/{row['communication_id']}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Received by the consumer."},
            OFFICER,
        )
        assert receipt.status_code == 200, receipt.text


@pytest.mark.operation("applications.price")
@pytest.mark.spec("174")
def test_the_pricing_operation_carries_the_report_that_it_used(api, db_path):
    report_id, score_id = pulled_report(api, "000-00-0720")
    terms = {"note_rate": "5.250", "used_credit_report_id": report_id}
    priced = api.post(f"/credit-requests/{REQUEST}/pricing", {"terms": terms, "change_reason": "test"}, OFFICER)
    assert priced.status_code == 200, priced.text
    rt = runtime(db_path)
    try:
        facts = rt.store.current("pricing_terms", priced.json()["pricing_terms_id"])
        assert facts["used_credit_report_id"].value == report_id
        assert facts["used_credit_score_id"].value == score_id
    finally:
        close_runtime(rt)


@pytest.mark.operation("decisions.record")
def test_a_decision_with_no_authority_is_refused_and_writes_nothing(api, db_path):
    set_status(db_path, "underwriting")
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "2000000.00", "applicant_stated")
    refused = deny(api, UW1)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "control"
    assert "IC-1" in refused.json()["error"]["spec_ids"]
    assert api.get(f"/applications/{APP}/decision", UW1).status_code == 404
    conn = connect(db_path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0] == 0
    finally:
        conn.close()
    assert deny(api, APPR1).status_code == 200


@pytest.mark.operation("decisions.record")
def test_a_decision_is_refused_by_role_gate_and_reason(api, db_path):
    assert deny(api, OFFICER).json()["error"]["code"] == "role"
    wrong_state = deny(api, UW1)
    assert wrong_state.status_code == 409
    assert wrong_state.json()["error"]["code"] == "workflow"
    set_status(db_path, "underwriting")
    approve = {"decision": "approve", "risk_rating": 7}
    blocked = api.post(f"/applications/{APP}/decision", approve, UW1)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "gate_blocked"
    assert {blocker["spec_id"] for blocker in blocked.json()["error"]["blockers"]} >= {"AR-10", "AR-15"}
    free_text = deny(api, UW1, reasons=("because I say so",))
    assert free_text.status_code == 422
    assert free_text.json()["error"]["code"] == "invalid_fact"
    assert api.get(f"/applications/{APP}/decision", UW1).status_code == 404


@pytest.mark.operation("decisions.record", "underwriting.record_standards", "underwriting.add_exception")
@pytest.mark.spec("CD-1")
def test_an_offer_with_a_standard_that_is_not_met_needs_an_exception(api, db_path):
    from tests.api.test_t12_atr import record_atr_for_offer

    set_status(db_path, "underwriting")
    assigned = api.post(
        f"/applications/{APP}/organization",
        {
            "originating_institution_id": "demo-originating-institution",
            "originating_office_id": "demo-originating-office",
        },
        OFFICER,
    )
    assert assigned.status_code == 200, assigned.text
    record_atr_for_offer(api, TERMS)
    prepare(db_path, g03=True)
    api.post(f"/applications/{APP}/underwriting/standards", {"standards": [{"standard": "dscr", "met": False}]}, UW1)
    offer = {
        "decision": "counteroffer",
        "risk_rating": 7,
        "reasons": ["repayment_capacity"],
        "counteroffer_terms": {REQUEST: TERMS},
        "counteroffer_expires_at": "2027-03-31",
    }
    refused = api.post(f"/applications/{APP}/decision", offer, UW1)
    assert refused.status_code == 403
    assert "CD-1" in refused.json()["error"]["spec_ids"]
    added = api.post(
        f"/applications/{APP}/underwriting/exceptions", {"standard": "dscr", "compensating_factors": "Reserves."}, UW1
    )
    assert added.status_code == 200, added.text
    offered = api.post(f"/applications/{APP}/decision", offer, APPR1)
    assert offered.status_code == 200, offered.text


@pytest.mark.operation("decisions.record", "decisions.get", "underwriting.record_standards")
@pytest.mark.spec("G-03", "CD-1")
def test_a_denial_for_a_standard_that_is_not_met_needs_no_exception(api, db_path):
    set_status(db_path, "underwriting")
    standards = [{"standard": "dscr", "measured": "0.94", "threshold": "1.25", "met": False}]
    api.post(f"/applications/{APP}/underwriting/standards", {"standards": standards}, UW1)
    decided = deny(api, APPR1)
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "denied"
    found = api.get(f"/applications/{APP}/decision", APPR1).json()
    assert [(item["standard"], item["met"]) for item in found["standards"]] == [("dscr", False)]
    assert not found["exceptions"]


# -- the reasons and the notice of action ----------------------------------------------------------------


@pytest.mark.operation("decisions.confirm_reasons")
def test_one_user_can_not_decide_and_confirm_the_reasons(api, db_path):
    set_status(db_path, "underwriting")
    decision_id = deny(api, UW1).json()["decision_id"]
    refused = api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW1)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "control"
    assert "G-04" in refused.json()["error"]["spec_ids"]
    assert api.post("/decisions/nothing/confirm-reasons", {}, UW2).status_code == 404
    assert api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2).status_code == 200
    found = api.get(f"/applications/{APP}/decision", UW1).json()
    assert found["reasons_reviewed_by"] == [UW2]


@pytest.mark.operation("decisions.send_notice")
@pytest.mark.spec("G-04")
def test_the_notice_is_stopped_by_gate_g04_until_the_reasons_are_confirmed(api, db_path):
    set_status(db_path, "underwriting")
    decision_id = deny(api, UW1).json()["decision_id"]
    blocked = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert blocked.status_code == 409
    error = blocked.json()["error"]
    assert error["code"] == "gate_blocked"
    assert "G04_REASONS_NOT_REVIEWED" in {blocker["code"] for blocker in error["blockers"]}
    general = api.post(
        f"/applications/{APP}/notices/N-01/send", {"method": "us_mail", "recipient_party_id": PARTY}, COMP
    )
    assert general.status_code == 409
    assert general.json()["error"]["blockers"] == error["blockers"]
    assert api.post("/decisions/nothing/notice", {"method": "us_mail"}, COMP).status_code == 404


@pytest.mark.operation("decisions.send_notice", "decisions.get", "notices.communication")
def test_the_notice_of_action_is_stored(api, db_path):
    decision_id = ready_for_notice(api, db_path)
    sent = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert sent.status_code == 200, sent.text
    ids = sent.json()["communication_ids"]
    assert len(ids) == 1
    stored = api.get(f"/communications/{ids[0]}", UW1).json()
    assert stored["notice_id"] == "N-01"
    assert stored["content"]
    found = api.get(f"/applications/{APP}/decision", UW1).json()
    assert found["notice"]["sent"] is True
    assert found["notice"]["communication_ids"] == ids
    assert found["notice"]["received_at"] is None


@pytest.mark.operation("decisions.send_notice")
def test_a_bad_method_is_refused(api, db_path):
    decision_id = ready_for_notice(api, db_path)
    refused = api.post(f"/decisions/{decision_id}/notice", {"method": "carrier_pigeon"}, COMP)
    assert refused.status_code in (403, 422)
    assert refused.json()["error"]["code"] in ("invalid_fact", "control")


@pytest.mark.operation("decisions.record_notice_receipt", "decisions.get")
def test_the_receipt_starts_the_review_clock(api, db_path):
    notice_sent(api, db_path)
    path = f"/applications/{APP}/decision/notice-receipt"
    received = api.post(path, {"received_on": "2027-04-05"}, OFFICER)
    assert received.status_code == 200, received.text
    assert received.json()["received_on"] == "2027-04-05"
    found = api.get(f"/applications/{APP}/decision", OFFICER).json()
    assert found["notice"]["received_at"].startswith("2027-04-05")
    again = api.post(path, {"received_on": "2027-04-06"}, OFFICER)
    assert again.status_code in (403, 409, 422)


@pytest.mark.operation("decisions.record_notice_receipt")
def test_a_receipt_with_no_notice_is_refused(api):
    path = f"/applications/{APP}/decision/notice-receipt"
    refused = api.post(path, {"received_on": "2027-04-05"}, OFFICER)
    assert refused.status_code in (403, 409, 422)
    assert "error" in refused.json()
    assert (
        api.post("/applications/nothing/decision/notice-receipt", {"received_on": "2027-04-05"}, OFFICER).status_code
        == 404
    )


@pytest.mark.operation("decisions.record_notice_receipt", "reviews.request")
@pytest.mark.parametrize(
    ("asked_on", "timely", "status"),
    [("2027-05-05", True, "under_review"), ("2027-05-06", False, "denied")],
)
def test_at16_the_review_window_through_the_api(api, db_path, asked_on, timely, status):
    notice_sent(api, db_path)
    api.post(f"/applications/{APP}/decision/notice-receipt", {"received_on": "2027-04-05"}, OFFICER)
    asked = api.post(f"/applications/{APP}/review", {"received_on": asked_on}, OFFICER)
    assert asked.status_code == 200, asked.text
    assert asked.json()["timely"] is timely
    assert asked.json()["reason"]
    assert asked.json()["status"] == status
    assert api.get(f"/applications/{APP}", OFFICER).json()["status"] == status


# -- the applicant's answer -------------------------------------------------------------------------


@pytest.mark.operation("decisions.record", "decisions.accept_counteroffer")
def test_a_counteroffer_can_be_accepted(api, db_path):
    from tests.api.test_t12_atr import record_atr_for_offer

    set_status(db_path, "underwriting")
    assigned = api.post(
        f"/applications/{APP}/organization",
        {
            "originating_institution_id": "demo-originating-institution",
            "originating_office_id": "demo-originating-office",
        },
        OFFICER,
    )
    assert assigned.status_code == 200, assigned.text
    record_atr_for_offer(api, TERMS)
    prepare(db_path, g03=True)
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
    assert offered.json()["status"] == "counter_offered"
    accepted = api.post(f"/applications/{APP}/counteroffer/accept", {}, OFFICER)
    assert accepted.status_code == 200, accepted.text
    assert accepted.json() == {"ok": True, "application_id": APP, "status": "approved"}


@pytest.mark.operation("decisions.accept_counteroffer", "decisions.reject_counteroffer")
def test_a_counteroffer_answer_needs_an_open_counteroffer(api):
    for answer in ("accept", "reject"):
        refused = api.post(f"/applications/{APP}/counteroffer/{answer}", {}, OFFICER)
        assert refused.status_code == 409
        assert refused.json()["error"]["code"] == "workflow"
    assert api.post("/applications/nothing/counteroffer/accept", {}, OFFICER).status_code == 404


@pytest.mark.operation("decisions.record", "decisions.reject_counteroffer")
def test_a_counteroffer_can_be_refused(api, db_path):
    from tests.api.test_t12_atr import record_atr_for_offer

    set_status(db_path, "underwriting")
    assigned = api.post(
        f"/applications/{APP}/organization",
        {
            "originating_institution_id": "demo-originating-institution",
            "originating_office_id": "demo-originating-office",
        },
        OFFICER,
    )
    assert assigned.status_code == 200, assigned.text
    record_atr_for_offer(api, TERMS)
    prepare(db_path, g03=True)
    api.post(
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
    refused = api.post(f"/applications/{APP}/counteroffer/reject", {}, OFFICER)
    assert refused.status_code == 200, refused.text
    assert refused.json()["status"] == "denied"


@pytest.mark.operation("decisions.accept_commitment", "decisions.commitment_not_accepted")
@pytest.mark.parametrize(
    ("act", "status"), [("commitment/accept", "closing_prep"), ("commitment/not-accepted", "approved_not_accepted")]
)
def test_the_commitment_answer(api, db_path, act, status):
    refused = api.post(f"/applications/{APP}/{act}", {}, OFFICER)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "workflow"
    set_status(db_path, "approved")
    done = api.post(f"/applications/{APP}/{act}", {}, OFFICER)
    assert done.status_code == 200, done.text
    assert done.json()["status"] == status


# -- the compensating control -----------------------------------------------------------------------


@pytest.mark.operation("decisions.record_compensating_control", "decisions.approve_compensating_control")
def test_a_control_needs_the_approval_of_another_user(api):
    def ask(requester, first, second):
        asked = api.post(
            f"/applications/{APP}/compensating-controls",
            {
                "pair": "enter_facts_vs_approve",
                "reason": "Only one staff member was on duty.",
                "first_users": [first],
                "second_user": second,
            },
            requester,
        )
        assert asked.status_code == 200, asked.text
        assert asked.json()["status"] == "pending"
        return f"/compensating-controls/{asked.json()['request_id']}/approve"

    # Only the compliance role approves. It is refused as the requester and as each user of the pair.
    for parties in ((COMP, UW2, UW1), (OFFICER, COMP, UW1), (OFFICER, UW2, COMP)):
        refused = api.post(ask(*parties), {}, COMP)
        assert refused.status_code == 403
        assert refused.json()["error"]["code"] == "control"
        assert "IC-2" in refused.json()["error"]["spec_ids"]
    path = ask(OFFICER, UW2, UW1)
    approved = api.post(path, {}, COMP)
    assert approved.status_code == 200, approved.text
    assert approved.json()["control_id"]
    again = api.post(path, {}, COMP)
    assert again.status_code == 403
    assert again.json()["error"]["code"] == "control"


@pytest.mark.operation("decisions.record_compensating_control", "decisions.approve_compensating_control")
def test_a_control_request_refusals(api):
    path = f"/applications/{APP}/compensating-controls"
    body = {"pair": "no_such_pair", "reason": "x", "first_users": [OFFICER], "second_user": UW1}
    refused = api.post(path, body, OFFICER)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "control"
    assert api.post("/applications/nothing/compensating-controls", body, OFFICER).status_code == 404
    assert api.post("/compensating-controls/nothing/approve", {}, COMP).status_code == 404


# -- no restricted value -----------------------------------------------------------------------------


@pytest.mark.operation("decisions.get", "underwriting.get")
def test_no_result_holds_a_value_of_the_restricted_store(api, db_path):
    determine(db_path, "AR-07", "applies", subject=REQUEST, monitoring_information_required=True)
    determine(db_path, "AR-08", "excluded", subject=REQUEST, collect_demographics=False)
    rt = runtime(db_path)
    try:
        record_monitoring(
            rt, APP, PARTY, {"sex": "female", "marital_status": "married"}, by=OFFICER, user_roles=["loan_officer"]
        )
    finally:
        close_runtime(rt)
    set_status(db_path, "underwriting")
    assert deny(api).status_code == 200
    texts = [
        api.get(f"/applications/{APP}/decision", UW1).text,
        api.get(f"/applications/{APP}/underwriting", UW1).text,
    ]
    for text in texts:
        assert "held apart from the credit file" in text
        assert "female" not in text
        assert "married" not in text


def test_each_risk_grade_of_the_delegations_has_a_label():
    """Walk finding: a saved grade of 6 or more showed "Not recorded"."""
    reference = Path(__file__).resolve().parents[2] / "data" / "reference"
    with (reference / "code_sets.csv").open() as handle:
        grades = {r[1] for r in csv.reader(handle) if r[0] == "credit_decision.risk_rating"}
    with (reference / "delegations.csv").open() as handle:
        used = {r["weakest_risk_rating"] for r in csv.DictReader(handle) if r["weakest_risk_rating"]}
    assert used <= grades
