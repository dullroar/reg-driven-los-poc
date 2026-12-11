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
