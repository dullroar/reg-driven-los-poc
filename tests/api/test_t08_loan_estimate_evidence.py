# ruff: noqa: F811
"""Supplemental Loan Estimate evidence is scoped and documented."""

import pytest

from tests.api.test_a12_trid_completion import APP, CR, OFFICER, trid_completion_setup  # noqa: F401


@pytest.mark.operation("trid.record_loan_estimate_evidence")
@pytest.mark.spec("N-08")
def test_loan_estimate_evidence_requires_request_document_and_typed_fields(api, trid_completion_setup):
    path = f"/applications/{APP}/credit-requests/{CR}/loan-estimate-evidence"
    body = {
        "evidence_document_id": "DOC-SETTLEMENT",
        "creditor_address": "Example address, Sampletown, ST 00000",
        "cost_offer_expires_at": "2027-03-15T17:00:00-05:00",
    }
    assert api.post(path, {**body, "evidence_document_id": "missing"}, OFFICER).status_code in (400, 422)
    assert api.post(path, {**body, "cost_offer_expires_at": "unknown"}, OFFICER).status_code in (400, 422)
    result = api.post(path, body, OFFICER)
    assert result.status_code == 200, result.text
    assert result.json()["event_id"]
