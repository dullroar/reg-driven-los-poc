"""The scorecard, the credit narrative and the scored decision over HTTP, with no screen."""

import pytest

from los.db.connection import connect
from tests.api.test_decisions import APP, APPR1, OFFICER, PARTY, REQUEST, TERMS, UW1, prepare, set_fact, set_status
from tests.organization_support import assign_office_api

CARD = f"/credit-requests/{REQUEST}/scorecard"
DECISION = f"/applications/{APP}/decision"
NARRATIVE = f"/applications/{APP}/underwriting/narrative"


def pull(api, db_path, tax_id):
    """Give the applicant of the seed a tax ID that chooses the score, and get the report."""
    set_fact(db_path, "party", PARTY, "tax_id", tax_id, "applicant_stated")
    body = {"permissible_purpose": "credit_transaction", "application_id": APP}
    pulled = api.post(f"/parties/{PARTY}/credit-reports/pull", body, OFFICER)
    assert pulled.status_code == 200, pulled.text
    return pulled.json()["credit_report_id"]


def ready_for_offer(db_path):
    """Replace the determinations that gate G-03 reads."""
    conn = connect(db_path)
    try:
        conn.execute(
            "UPDATE determination SET superseded_at = 'x' WHERE rule_id IN"
            " ('AR-10', 'AR-11', 'AR-12', 'AR-13', 'AR-15', 'AR-17')"
        )
        conn.commit()
    finally:
        conn.close()
    prepare(db_path, g03=True)


def scored(api, decision, user=UW1, **more):
    body = {"decision": decision, "risk_rating": 6, "decision_basis": "scored", **more}
    return api.post(DECISION, body, user)


@pytest.mark.operation("underwriting.scorecard")
@pytest.mark.parametrize(
    ("tax_id", "recommendation"),
    [("000-00-0720", "approve"), ("000-00-0700", "refer"), ("000-00-0640", "decline"), (None, "not_scored")],
)
def test_the_scorecard_gives_each_recommendation(api, db_path, tax_id, recommendation):
    report_id = pull(api, db_path, tax_id) if tax_id else None
    found = api.get(CARD, OFFICER)
    assert found.status_code == 200, found.text
    body = found.json()
    assert body["recommendation"] == recommendation
    assert body["reason"]
    assert (body["application_id"], body["credit_request_id"], body["amount"]) == (APP, REQUEST, "250000.00")
    assert body["limits"] == {
        "enabled": True,
        "max_amount": "250000.00",
        "approve_min_score": 720,
        "refer_min_score": 660,
    }
    assert [(item["party_id"], item["credit_report_id"]) for item in body["scores"]] == [(PARTY, report_id)]
    assert bool(body["denial_reasons"]) is (recommendation == "decline")


@pytest.mark.operation("underwriting.scorecard")
def test_the_scorecard_refuses_a_role_and_an_unknown_request(api):
    for user in ("u-csr", "u-appraiser", "u-closer"):
        assert api.get(CARD, user).json()["error"]["code"] == "role", user
    for user in (UW1, APPR1, "u-comp", "u-exam"):
        assert api.get(CARD, user).status_code == 200, user
    assert api.get("/credit-requests/nothing/scorecard", UW1).status_code == 404


@pytest.mark.operation("decisions.record", "decisions.get")
@pytest.mark.spec("023", "173")
def test_a_scored_denial_carries_specific_reasons(api, db_path):
    report_id = pull(api, db_path, "000-00-0640")
    set_status(db_path, "underwriting")
    decided = scored(api, "deny")
    assert decided.status_code == 200, decided.text
    found = api.get(DECISION, UW1).json()
    assert found["decision_basis"] == "scored"
    assert [item["code"] for item in found["reasons"]] == [
        "recent_delinquency",
        "high_revolving_use",
        "many_balances",
        "recent_inquiries",
    ]
    assert [item["credit_report_id"] for item in found["credit_reports_used"]] == [report_id]


@pytest.mark.operation("decisions.record")
def test_a_scored_decision_against_the_recommendation_is_refused(api, db_path):
    pull(api, db_path, "000-00-0700")
    set_status(db_path, "underwriting")
    refused = scored(api, "deny")
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "invalid_fact")
    assert "refer" in refused.json()["error"]["message"]
    assert api.get(DECISION, UW1).status_code == 404


@pytest.mark.operation("decisions.record", "decisions.get")
@pytest.mark.spec("IC-1", "199")
def test_a_scored_approval_needs_the_delegated_authority(api, db_path):
    from tests.api.test_t12_atr import record_atr_for_offer

    pull(api, db_path, "000-00-0750")
    set_status(db_path, "underwriting")
    assign_office_api(api, APP)
    record_atr_for_offer(api, TERMS)
    ready_for_offer(db_path)
    conn = connect(db_path)
    try:
        conn.execute("UPDATE delegation SET max_exposure = '100000.00' WHERE delegation_id = 'DEL-UW'")
        conn.commit()
    finally:
        conn.close()
    terms = {"approved_terms": {REQUEST: TERMS}}
    refused = scored(api, "approve", **terms)
    assert refused.status_code == 403, refused.text
    assert "IC-1" in refused.json()["error"]["spec_ids"]
    assert api.get(DECISION, UW1).status_code == 404
    approved = scored(api, "approve", APPR1, **terms)
    assert approved.status_code == 200, approved.text
    assert api.get(DECISION, APPR1).json()["decision_basis"] == "scored"


@pytest.mark.operation("underwriting.record_narrative", "underwriting.get", "decisions.get")
@pytest.mark.spec("042")
def test_the_analyst_writes_the_narrative_before_the_decision(api, db_path):
    set_status(db_path, "underwriting")
    path = f"/applications/{APP}/underwriting"
    assert api.get(path, UW1).json()["credit_narrative"] is None
    for text in ("First text.", "The cash flow supports the loan."):
        written = api.post(NARRATIVE, {"credit_narrative": text}, UW1)
        assert written.status_code == 200, written.text
    assert api.get(path, APPR1).json()["credit_narrative"] == "The cash flow supports the loan."
    body = {"decision": "deny", "risk_rating": 7, "reasons": ["credit_history"]}
    assert api.post(DECISION, body, UW1).status_code == 200
    found = api.get(DECISION, UW1).json()
    assert (found["decision_basis"], found["credit_narrative"]) == ("judgmental", "The cash flow supports the loan.")
    late = api.post(NARRATIVE, {"credit_narrative": "Too late."}, UW1)
    assert (late.status_code, late.json()["error"]["code"]) == (409, "workflow")


@pytest.mark.operation("underwriting.record_narrative", "facts.record")
def test_only_the_analyst_writes_the_narrative(api):
    for user in (OFFICER, APPR1, "u-comp", "u-exam"):
        assert api.post(NARRATIVE, {"credit_narrative": "x"}, user).json()["error"]["code"] == "role", user
    empty = api.post(NARRATIVE, {"credit_narrative": " "}, UW1)
    assert (empty.status_code, empty.json()["error"]["code"]) == (422, "invalid_fact")
    unknown = api.post("/applications/nothing/underwriting/narrative", {"credit_narrative": "x"}, UW1)
    assert unknown.status_code == 404
    around = api.post(
        f"/entities/application/{APP}/facts",
        {"values": {"credit_narrative": "x"}, "source": "staff_observed"},
        OFFICER,
    )
    assert (around.status_code, around.json()["error"]["code"]) == (422, "invalid_fact")
