# ruff: noqa: F811
"""Settlement evidence is request scoped and supported by a document."""

import pytest

from tests.api.test_a12_trid_completion import APP, CR, OFFICER, trid_completion_setup  # noqa: F401


@pytest.mark.operation("trid.record_closing_disclosure_evidence")
@pytest.mark.spec("N-08")
def test_closing_disclosure_evidence_refuses_missing_document_and_other_request(api, trid_completion_setup):
    path = f"/applications/{APP}/credit-requests/{CR}/closing-disclosure-evidence"
    body = {
        "evidence_document_id": "missing",
        "charges": [],
        "general_lender_credits": "0",
        "specific_lender_credits": "0",
        "settlement": {
            "table": "alternative",
            "closing_date": "2027-03-20",
            "disbursement_date": "2027-03-20",
            "settlement_agent": "Example Settlement",
            "settlement_file_number": "EX-1",
            "loan_amount": "1000",
            "payoffs": "900",
        },
    }
    assert api.post(path, body, OFFICER).status_code in (400, 422)
    assert api.post(
        path.replace(CR, "missing"), {**body, "evidence_document_id": "DOC-SETTLEMENT"}, OFFICER
    ).status_code in (400, 422)


@pytest.mark.operation("trid.record_closing_disclosure_evidence")
@pytest.mark.spec("N-08")
def test_closing_disclosure_evidence_refuses_unsupported_fee_inventory(api, trid_completion_setup):
    path = f"/applications/{APP}/credit-requests/{CR}/closing-disclosure-evidence"
    body = {
        "evidence_document_id": "DOC-SETTLEMENT",
        "charges": [],
        "general_lender_credits": "0",
        "specific_lender_credits": "0",
        "settlement": {
            "table": "alternative",
            "closing_date": "2027-03-20",
            "disbursement_date": "2027-03-20",
            "settlement_agent": "Example Settlement",
            "settlement_file_number": "EX-1",
            "loan_amount": "1000",
            "payoffs": "900",
        },
    }
    bad = {
        **body,
        "charges": [
            {
                "fee_id": "other-request",
                "section": "f1",
                "label": "Fee",
                "amount": "1",
                "paid": {
                    "borrower_at": "1",
                    "borrower_before": "0",
                    "seller_at": "0",
                    "seller_before": "0",
                    "others": "0",
                },
            }
        ],
    }
    assert api.post(path, bad, OFFICER).status_code in (400, 422)


@pytest.mark.operation("trid.record_closing_disclosure_evidence")
@pytest.mark.spec("N-08")
def test_closing_disclosure_evidence_records_a_documented_empty_inventory(api, trid_completion_setup):
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import REFERENCE_DIR

    rt = open_runtime(api.db, reference_dir=REFERENCE_DIR)
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("CD-EMPTY-REQUEST", APP, "2027-03-01T10:00:00-06:00", OFFICER),
    )
    close_runtime(rt)
    path = f"/applications/{APP}/credit-requests/CD-EMPTY-REQUEST/closing-disclosure-evidence"
    body = {
        "evidence_document_id": "DOC-SETTLEMENT",
        "charges": [],
        "general_lender_credits": "0",
        "specific_lender_credits": "0",
        "settlement": {
            "table": "alternative",
            "closing_date": "2027-03-20",
            "disbursement_date": "2027-03-20",
            "settlement_agent": "Example Settlement",
            "settlement_file_number": "EX-1",
            "loan_amount": "1000",
            "payoffs": "900",
        },
    }
    result = api.post(path, body, OFFICER)
    assert result.status_code == 200, result.text
    assert result.json()["event_id"]
