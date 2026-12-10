"""Next-step advice is tied to an operation's actual authority."""

from tests.api.test_closing import closing  # noqa: F401 - shared API fixture
from tests.api.test_decisions import APP, set_status


def test_stop_gate_advice_identifies_authorized_office_act(api, db_path):
    set_status(db_path, "underwriting")
    response = api.get(f"/applications/{APP}/gates/G-03", "u-officer", decision="approve")
    assert response.status_code == 200
    item = next(b for b in response.json()["blockers"] if b["code"] == "G03_ORGANIZATION_MISSING")
    assert item["next_step"] == {
        "text": "Ask a Loan Officer to record the originating institution and office.",
        "role": "loan_officer",
        "operation": "organizations.assign",
    }


def test_stop_unknown_code_has_no_invented_advice(api, db_path):
    set_status(db_path, "underwriting")
    response = api.get(f"/applications/{APP}/gates/G-03", "u-officer", decision="approve")
    other = next(b for b in response.json()["blockers"] if b["code"] != "G03_ORGANIZATION_MISSING")
    assert other["next_step"]["role"] == "compliance"
    assert other["next_step"]["operation"] == "gates.check"


def test_stop_office_recommendation_names_real_authorized_operation(api):
    response = api.get("/operations", "u-officer")
    assert response.status_code == 200
    item = next(row for row in response.json()["items"] if row["name"] == "organizations.assign")
    assert "loan_officer" in item["roles"]
    assert "examiner" not in item["roles"]


def test_stop_closing_term_advice_matches_real_closer_operation(api):
    data = api.get(f"/applications/{APP}/closing", "u-officer").json()
    item = next(b for b in data["blockers"] if b["code"] == "G05_TERMS_MISSING")
    assert item["next_step"]["role"] == "closer"
    assert item["next_step"]["operation"] == "closing.get"
    response = api.get("/operations", "u-officer")
    operation = next(x for x in response.json()["items"] if x["name"] == item["next_step"]["operation"])
    assert not operation["roles"] or "closer" in operation["roles"]


def test_stop_valuation_missing_names_real_analyst_review(api, db_path):
    from los.db.connection import connect
    from tests.api.test_decisions import determine
    from tests.api.test_scorecard import ready_for_offer

    set_status(db_path, "underwriting")
    ready_for_offer(db_path)
    conn = connect(db_path)
    try:
        conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-13'")
        conn.commit()
    finally:
        conn.close()
    determine(db_path, "AR-13", "appraisal_licensed_or_certified", subject="s01-cl-1")
    response = api.get(f"/applications/{APP}/gates/G-03", "u-officer", decision="approve")
    assert response.status_code == 200
    item = next(b for b in response.json()["blockers"] if b["code"] == "G03_VALUATION_MISSING")
    assert item["next_step"]["role"] == "underwriter"
    assert item["next_step"]["operation"] == "gates.check"


def test_stop_fallback_review_is_available_to_compliance(api, db_path):
    set_status(db_path, "underwriting")
    response = api.get(f"/applications/{APP}/gates/G-03", "u-comp", decision="approve")
    assert response.status_code == 200
    item = next(b for b in response.json()["blockers"] if b["code"] != "G03_ORGANIZATION_MISSING")
    assert item["next_step"]["role"] == "compliance"
    assert item["next_step"]["operation"] == "gates.check"


def test_stop_changed_executed_terms_do_not_suggest_unauthorized_correction(closing):  # noqa: F811
    from tests.api.test_closing import APP as CLOSE_APP
    from tests.api.test_closing import CLOSER, OFFICER, TERMS
    from tests.api.test_closing import REQUEST as CLOSE_REQUEST

    changed = closing.post(
        f"/credit-requests/{CLOSE_REQUEST}/executed-terms", {"terms": {**TERMS, "rate": "5.260"}}, CLOSER
    )
    assert changed.status_code == 200
    result = closing.get(f"/applications/{CLOSE_APP}/closing", OFFICER).json()
    item = next(b for b in result["blockers"] if b["code"] == "G05_TERMS_DIFFER")
    assert item["next_step"]["role"] == "closer"
    assert item["next_step"]["operation"] == "closing.get"


def test_stop_closing_valuation_copy_requests_review_without_claiming_delivery(closing, db_path):  # noqa: F811
    from los.db.connection import connect
    from tests.api.test_closing import APP as CLOSE_APP
    from tests.api.test_closing import OFFICER
    from tests.api.test_closing import REQUEST as CLOSE_REQUEST
    from tests.api.test_decisions import determine

    conn = connect(db_path)
    try:
        conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-07'")
        conn.commit()
    finally:
        conn.close()
    determine(db_path, "AR-07", "required", subject=CLOSE_REQUEST, appraisal_copies_required=True)
    response = closing.get(f"/applications/{CLOSE_APP}/closing", OFFICER)
    assert response.status_code == 200
    item = next(b for b in response.json()["blockers"] if b["code"] == "DL-14_NOT_MET")
    assert item["next_step"]["role"] == "loan_officer"
    assert item["next_step"]["operation"] == "gates.check"
    assert "review" in item["next_step"]["text"]
