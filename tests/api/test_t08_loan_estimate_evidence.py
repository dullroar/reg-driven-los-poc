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
        "cost_offer_expires_at": "2027-03-15T17:00:00-05:00",
    }
    assert api.post(path, {**body, "evidence_document_id": "missing"}, OFFICER).status_code in (400, 422)
    assert api.post(path, {**body, "cost_offer_expires_at": "unknown"}, OFFICER).status_code in (400, 422)
    result = api.post(path, body, OFFICER)
    assert result.status_code == 200, result.text
    assert result.json()["event_id"]


@pytest.mark.operation("trid.record_loan_estimate_evidence")
@pytest.mark.spec("N-08")
def test_loan_estimate_evidence_allows_absent_cost_offer_expiry(api, trid_completion_setup):
    path = f"/applications/{APP}/credit-requests/{CR}/loan-estimate-evidence"
    result = api.post(path, {"evidence_document_id": "DOC-SETTLEMENT", "rate_locked": False}, OFFICER)
    assert result.status_code == 200, result.text


@pytest.mark.operation("trid.record_loan_estimate_evidence")
@pytest.mark.spec("N-08")
def test_loan_estimate_evidence_rate_lock_is_separate_from_cost_offer(api, trid_completion_setup):
    path = f"/applications/{APP}/credit-requests/{CR}/loan-estimate-evidence"
    body = {
        "evidence_document_id": "DOC-SETTLEMENT",
        "rate_locked": True,
        "rate_lock_expires_at": "2027-03-20T17:00:00-05:00",
        "cost_offer_expires_at": "2027-03-15T17:00:00-05:00",
    }
    assert api.post(path, {**body, "rate_lock_expires_at": None}, OFFICER).status_code in (400, 422)
    assert api.post(path, {**body, "rate_locked": False}, OFFICER).status_code in (400, 422)
    result = api.post(path, body, OFFICER)
    assert result.status_code == 200, result.text
