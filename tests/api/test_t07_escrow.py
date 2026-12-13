"""The account and statement evidence operations are available without a screen."""

import sqlite3

import pytest


@pytest.mark.operation(
    "escrow.establish", "escrow.record_settlement", "escrow.preview_statement", "escrow.record_statement"
)
@pytest.mark.spec("132", "231", "232", "DL-40", "N-19", "AT-52")
def test_escrow_api_requires_scoped_account_and_delivery_evidence(api, db_path):
    with sqlite3.connect(db_path) as conn:
        now = "2027-03-01T08:00:00-06:00"
        conn.execute(
            "INSERT INTO application (id, created_at, created_by) VALUES ('escrow-app', ?, 'u-officer')", (now,)
        )
        conn.execute(
            "INSERT INTO credit_request (id, application_id, created_at, created_by) "
            "VALUES ('escrow-request', 'escrow-app', ?, 'u-officer')",
            (now,),
        )
        conn.execute("INSERT INTO document (id, created_at, created_by) VALUES ('escrow-doc', ?, 'u-officer')", (now,))
    base = "/applications/escrow-app/credit-requests/escrow-request"
    result = api.post(
        f"{base}/escrow-accounts",
        {
            "established_at": "2027-03-01T08:00:00-06:00",
            "analysis_at": "2027-03-01T07:00:00-06:00",
            "analysis_document_id": "escrow-doc",
            "account_document_id": "escrow-doc",
            "first_payment_date": "2027-04-01",
            "loan_condition": True,
            "mortgage_payment": "1000",
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-12-01",
                    "source": "bill",
                    "deadlines_reviewed": True,
                    "document_id": "escrow-doc",
                }
            ],
        },
        "u-officer",
    )
    assert result.status_code == 200, result.text
    account = result.json()["event_id"]
    preview = api.get(f"{base}/escrow-accounts/{account}/statement", "u-officer")
    assert preview.status_code == 200, preview.text
    assert preview.json()["monthly_escrow"] == "100"
    settlement = api.post(
        f"{base}/escrow-settlements",
        {
            "account_event_id": account,
            "settlement_at": "2027-03-01T08:30:00-06:00",
            "settlement_document_id": "escrow-doc",
        },
        "u-officer",
    )
    assert settlement.status_code == 200, settlement.text
    missing = api.post(
        f"{base}/escrow-statements",
        {
            "account_event_id": account,
            "recipient_party_id": "missing",
            "provided_at": "2027-03-01T08:45:00-06:00",
            "delivery_method": "in_person",
            "statement_document_id": "escrow-doc",
            "delivery_document_id": "escrow-doc",
            "content_confirmed": True,
        },
        "u-officer",
    )
    assert missing.status_code == 422


@pytest.mark.spec("DL-40", "232")
def test_escrow_voluntary_account_has_establishment_deadline_before_settlement(api):
    from tests.api.respa_fixture import attest_home

    app, request, officer = "s01-app-1", "s01-cr-1", "u-officer"
    attest_home(api, app, request, "s01-cl-1", "s01-col-1", officer, "2027-02-22")
    doc = api.post("/documents", {"document_type": "other", "source": "Synthetic escrow analysis"}, officer)
    assert doc.status_code == 200, doc.text
    doc_id = doc.json()["document_id"]
    made = api.post(
        f"/applications/{app}/credit-requests/{request}/escrow-accounts",
        {
            "established_at": "2027-01-01T08:00:00-06:00",
            "analysis_at": "2027-01-01T07:00:00-06:00",
            "analysis_document_id": doc_id,
            "account_document_id": doc_id,
            "first_payment_date": "2027-04-01",
            "loan_condition": False,
            "mortgage_payment": "1000",
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-12-01",
                    "source": "synthetic bill",
                    "deadlines_reviewed": True,
                    "document_id": doc_id,
                }
            ],
        },
        officer,
    )
    assert made.status_code == 200, made.text
    rows = api.get(f"/applications/{app}/deadlines", officer).json()["legal"]
    duty = next(item for item in rows if item["deadline_rule_id"] == "DL-40")
    assert duty["due_at"] == "2027-02-15"
    assert duty["status"] == "missed"
    # A pre-upgrade optional account had an open row with no calculated date.
    original_id = duty["deadline_id"]
    with sqlite3.connect(api.db) as conn:
        conn.execute("UPDATE deadline SET due_at=NULL, status='open' WHERE deadline_id=?", (original_id,))
    assert api.post("/jobs/daily", {"today": "2027-03-01"}, "u-admin").status_code == 200
    refreshed = api.get(f"/applications/{app}/deadlines", officer).json()["legal"]
    recovered = next(item for item in refreshed if item["deadline_id"] == original_id)
    assert recovered["due_at"] == "2027-02-15" and recovered["status"] == "missed"
    report = api.get(f"/applications/{app}/regimes", "u-exam").json()
    respa = next(item for item in report["regimes"] if item["regime_id"] == "respa")
    reason = next(reason for reason in respa["reasons"] if reason["rule"] == "DL-40")
    assert "12 U.S.C. 2609(c)(1)" in reason["citation"]
    resolved = api.get("/citations/resolve", "u-exam", citation=reason["citation"])
    assert resolved.status_code == 200, resolved.text
    assert any("USCODE-2024-title12" in (part["url"] or "") for part in resolved.json()["parts"])


@pytest.mark.spec("DL-40", "232")
@pytest.mark.parametrize("covered", [True, False])
def test_escrow_optional_account_accepts_documented_delivery_without_settlement(api, covered):
    from tests.api.respa_fixture import attest_home

    app, request, officer = "s01-app-1", "s01-cr-1", "u-officer"
    if covered:
        attest_home(api, app, request, "s01-cl-1", "s01-col-1", officer, "2027-02-22")
    docs = []
    for source in ("Synthetic analysis", "Synthetic statement", "Synthetic delivery"):
        response = api.post("/documents", {"document_type": "other", "source": source}, officer)
        assert response.status_code == 200, response.text
        docs.append(response.json()["document_id"])
    base = f"/applications/{app}/credit-requests/{request}"
    account = api.post(
        base + "/escrow-accounts",
        {
            "established_at": "2027-03-01T08:00:00-06:00",
            "analysis_at": "2027-03-01T07:00:00-06:00",
            "analysis_document_id": docs[0],
            "account_document_id": docs[0],
            "first_payment_date": "2027-04-01",
            "loan_condition": False,
            "mortgage_payment": "1000",
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-12-01",
                    "source": "synthetic bill",
                    "deadlines_reviewed": True,
                    "document_id": docs[0],
                }
            ],
        },
        officer,
    )
    assert account.status_code == 200, account.text
    delivered = api.post(
        base + "/escrow-statements",
        {
            "account_event_id": account.json()["event_id"],
            "recipient_party_id": "s01-party-1",
            "provided_at": "2027-03-01T08:30:00-06:00",
            "delivery_method": "in_person",
            "statement_document_id": docs[1],
            "delivery_document_id": docs[2],
            "content_confirmed": True,
        },
        officer,
    )
    assert delivered.status_code == 200, delivered.text
    rows = api.get(f"/applications/{app}/deadlines", officer).json()["legal"]
    duty = next(item for item in rows if item["deadline_rule_id"] == "DL-40")
    assert duty["status"] == ("met" if covered else "open")
    assert duty["satisfied_by_event_id"] == (delivered.json()["event_id"] if covered else None)


@pytest.mark.spec("DL-40", "232")
def test_escrow_unknown_coverage_stays_review_after_daily_job(api):
    app, request, officer = "s01-app-1", "s01-cr-1", "u-officer"
    doc = api.post("/documents", {"document_type": "other", "source": "Synthetic analysis"}, officer).json()[
        "document_id"
    ]
    made = api.post(
        f"/applications/{app}/credit-requests/{request}/escrow-accounts",
        {
            "established_at": "2027-01-01T08:00:00-06:00",
            "analysis_at": "2027-01-01T07:00:00-06:00",
            "analysis_document_id": doc,
            "account_document_id": doc,
            "first_payment_date": "2027-04-01",
            "loan_condition": False,
            "mortgage_payment": "1000",
            "charges": [
                {
                    "kind": "tax",
                    "amount": "1200",
                    "disbursement_date": "2027-12-01",
                    "source": "synthetic bill",
                    "deadlines_reviewed": True,
                    "document_id": doc,
                }
            ],
        },
        officer,
    )
    assert made.status_code == 200, made.text

    def duty():
        rows = api.get(f"/applications/{app}/deadlines", officer).json()["legal"]
        return next(item for item in rows if item["deadline_rule_id"] == "DL-40")

    assert duty()["status"] == "open"
    # Reproduce a row persisted by the earlier projection before this repair.
    with sqlite3.connect(api.db) as conn:
        conn.execute(
            "UPDATE deadline SET due_at='2027-02-15' WHERE deadline_rule_id='DL-40' AND application_id=?", (app,)
        )
    assert api.post("/jobs/daily", {"today": "2027-03-02"}, "u-admin").status_code == 200
    assert duty()["status"] == "open"
