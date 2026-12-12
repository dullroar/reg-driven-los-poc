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


@pytest.mark.operation("trid.record_loan_estimate_evidence")
@pytest.mark.spec("N-08")
def test_loan_estimate_contract_evidence_is_typed(api, trid_completion_setup):
    path = f"/applications/{APP}/credit-requests/{CR}/loan-estimate-evidence"
    contract = {
        "principal_may_increase": False,
        "rate_may_increase": False,
        "payment_may_increase": False,
        "prepayment_penalty": False,
        "balloon_payment": False,
        "payment_changes_other_than_rate": False,
        "seasonal": False,
        "assumable": False,
        "late_days": 15,
        "late_charge": "5",
        "late_charge_unit": "percent",
        "servicing": "retain",
    }
    body = {"evidence_document_id": "DOC-SETTLEMENT", "contract": contract}
    assert api.post(path, {**body, "contract": {**contract, "prepayment_penalty": "no"}}, OFFICER).status_code in (
        400,
        422,
    )
    result = api.post(path, body, OFFICER)
    assert result.status_code == 200, result.text


@pytest.fixture
def loan_estimate_fixed_api(api):
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import NOW, REFERENCE_DIR
    from tests.services.test_disclosures import build_disclosure_test_application, prepare_loan_estimate_fixed_app

    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        prepare_loan_estimate_fixed_app(build_disclosure_test_application(rt))
    finally:
        close_runtime(rt)
    return api


@pytest.mark.operation("notices.preview", "notices.send", "notices.communication")
@pytest.mark.spec("N-08")
def test_loan_estimate_http_preview_send_and_saved_notice(loan_estimate_fixed_api):
    from tests.services.test_disclosures import APP, CR

    api = loan_estimate_fixed_api
    base = f"/applications/{APP}/notices/N-08-LE"
    preview = api.get(f"{base}/preview", OFFICER, credit_request_id=CR)
    assert preview.status_code == 200, preview.text
    assert "Cash to Close: 700" in preview.json()["text"]
    sent = api.post(f"{base}/send", {"recipient_party_id": "P1", "method": "us_mail", "credit_request_id": CR}, OFFICER)
    assert sent.status_code == 200, sent.text
    communication = api.get(f"/communications/{sent.json()['communication_ids'][0]}", OFFICER)
    assert communication.status_code == 200, communication.text
    data = communication.json()
    assert data["data_snapshot"]["request_id"] == CR
    assert data["data_snapshot"]["cash_to_close"]["cash_to_close"] == "700.00"
    assert "Date Issued: 2027-03-01" in data["content"]


@pytest.mark.operation("notices.preview")
@pytest.mark.spec("N-08")
def test_loan_estimate_http_preview_names_missing_applicant_postal_code(loan_estimate_fixed_api):
    from tests.services.test_disclosures import APP, CR

    api = loan_estimate_fixed_api
    update = api.post(
        "/entities/address/ADDR-P1/facts",
        {"values": {"postal_code": "Unknown"}, "source": "document", "change_reason": "Fictional address review"},
        OFFICER,
    )
    assert update.status_code == 200, update.text
    preview = api.get(f"/applications/{APP}/notices/N-08-LE/preview", OFFICER, credit_request_id=CR)
    assert preview.status_code == 422, preview.text
    assert "Applicants" in preview.text and "postal code" in preview.text
