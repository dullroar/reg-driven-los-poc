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
    return party


def ready_joint_offer(db_path):
    set_status(db_path, "underwriting")
    prepare(db_path, g03=True)


@pytest.mark.operation("decisions.record")
@pytest.mark.spec("055", "G-03")
def test_joint_offer_without_joint_evidence_is_blocked(api, db_path):
    ready_joint_offer(db_path)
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
    ready_joint_offer(db_path)
    response = api.post(
        f"/applications/{APP}/decision",
        {"decision": "approve", "risk_rating": 7, "approved_terms": {REQUEST: TERMS}},
        UW1,
    )
    assert response.status_code == 200, response.text


@pytest.mark.operation("decisions.record", "decisions.confirm_reasons", "decisions.send_notice")
def test_joint_denial_and_notice_do_not_require_joint_intent(api, db_path):
    ready_joint_offer(db_path)
    add_joint_applicant(api, db_path)
    decision = deny(api)
    assert decision.status_code == 200, decision.text
    decision_id = decision.json()["decision_id"]
    confirmed = api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2)
    assert confirmed.status_code == 200, confirmed.text
    notice = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert notice.status_code == 200, notice.text
