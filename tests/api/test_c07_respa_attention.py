"""C07 public regime projections retain current review alongside history."""

from tests.api.respa_fixture import attest_home
from tests.api.test_c03_respa_x_manual import (
    test_respa_x_documented_corporate_request_has_persisted_typed_occurrence as exercise_historical_x,
)
from tests.api.test_respa_counseling import APP, BASE, CREDIT, OFFICER, document
from tests.api.test_respa_referral_draft import PATH, PERSON, REQUEST


def respa(api):
    result = api.get(f"/applications/{APP}/regimes", "u-exam")
    assert result.status_code == 200, result.text
    return next(row for row in result.json()["regimes"] if row["regime_id"] == "respa")


def test_respa_missing_office_calendar_is_attention_for_exact_request(api):
    attest_home(api, APP, CREDIT, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    response = api.post(
        f"{BASE}/respa-counseling-triggers",
        {
            "trigger_kind": "sufficient_information",
            "received_at": "2027-02-22T10:00:00-06:00",
            "received_by": "lender",
            "evidence_document_id": document(api, "Synthetic receipt"),
        },
        OFFICER,
    )
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    row = next(row for row in rows if row["deadline_rule_id"] == "DL-35" and row["subject_id"] == CREDIT)
    assert row["status"] == "open" and row["due_at"] is None
    mark = respa(api)
    assert mark["mark"] == "attention"
    assert any(r["rule"] == "DL-35" and r["subject_id"] == CREDIT for r in mark["reasons"])


def test_respa_unresolved_required_use_is_scoped_attention(api):
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    body = {
        "credit_request_id": REQUEST,
        "recipient_party_id": PERSON,
        "provider_party_id": "inst-party-appraiser",
        "referral_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": document(api, "Referral"),
        "relationship_evidence": "Fictional interest",
        "required_use": True,
        "referrer_type": "lender",
    }
    response = api.post(PATH, body, OFFICER)
    assert response.status_code == 200, response.text
    mark = respa(api)
    assert mark["mark"] == "attention"
    assert any(r["rule"] == "DL-39" and r["subject_id"] == REQUEST for r in mark["reasons"])


def test_respa_historical_met_and_current_x_scope_review_are_distinct(api):
    exercise_historical_x(
        api,
        "DL-37",
        "sufficient_information",
        "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/",
        False,
    )
    rows = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    historical = next(r for r in rows if r["deadline_rule_id"] == "DL-37" and r["subject_id"] == REQUEST)
    assert historical["status"] == "met" and historical["satisfied_by_event_id"]
    mark = respa(api)
    assert mark["mark"] == "attention"
    assert any(r["rule"] == "DL-37" and r["subject_id"] == REQUEST for r in mark["reasons"])


def test_respa_required_use_review_stays_open_after_daily_job(api):
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    referral = api.post(
        PATH,
        {
            "credit_request_id": REQUEST,
            "recipient_party_id": PERSON,
            "provider_party_id": "inst-party-appraiser",
            "referral_at": "2027-03-01T08:00:00-06:00",
            "source_document_id": document(api, "Synthetic referral"),
            "relationship_evidence": "Synthetic interest",
            "required_use": True,
            "referrer_type": "lender",
        },
        OFFICER,
    )
    assert referral.status_code == 200, referral.text
    import sqlite3

    with sqlite3.connect(api.db) as conn:
        conn.execute(
            "UPDATE deadline SET due_at='2027-03-01' WHERE deadline_rule_id='DL-39' AND application_id=?", (APP,)
        )
    assert api.post("/jobs/daily", {"today": "2027-03-02"}, "u-admin").status_code == 200
    rows = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    row = next(item for item in rows if item["deadline_rule_id"] == "DL-39")
    assert row["status"] == "open"
    assert "timing alternative" in row["note"]
