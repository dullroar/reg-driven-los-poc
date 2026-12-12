import pytest

from tests.api.test_decisions import APP, OFFICER, REQUEST, UW1
from tests.calc.test_t11_dti import evidence


def linked_evidence(api):
    data = evidence()
    response = api.post(
        "/documents", {"document_type": "other", "source": "Synthetic evidence", "application_id": APP}, OFFICER
    )
    assert response.status_code == 200, response.text
    document = response.json()["document_id"]
    data["income"][0]["supporting_document_id"] = document
    data["debts"][0].update(
        supporting_document_id=document, credit_report_document_id=document, absent_from_credit_report=True
    )
    return data


@pytest.mark.operation("underwriting.record_dti", "underwriting.preview_dti")
@pytest.mark.spec("038")
def test_dti_record_preview_and_request_scope(api):
    path = f"/credit-requests/{REQUEST}/dti"
    response = api.post(path, {"evidence": linked_evidence(api)}, UW1)
    assert response.status_code == 200, response.text
    recorded = response.json()
    assert recorded["dti_percent"] == "35.00"
    assert recorded["status"] == "complete"
    assert recorded["calculation_id"] == recorded["input_version"]
    assert api.get(path, UW1).json() == recorded
    assert api.get("/credit-requests/missing/dti", UW1).status_code == 404


def test_dti_source_versions_become_stale(api, db_path):
    from tests.api.test_decisions import set_fact

    path = f"/credit-requests/{REQUEST}/dti"
    data = linked_evidence(api)
    first = api.post(path, {"evidence": data}, UW1).json()
    set_fact(db_path, "credit_request", REQUEST, "respa_lender_basis", {"source": "Charter review"}, "document")
    assert api.get(path, UW1).json()["status"] == "complete"
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "987654.00", "applicant_stated")
    current = api.get(path, UW1).json()
    assert current["calculation_id"] == first["calculation_id"]
    assert current["status"] == "stale"
    assert current["stale"] is True
    second = api.post(path, {"evidence": data}, UW1).json()
    assert second["calculation_id"] != first["calculation_id"]
    assert second["status"] == "complete"


def test_dti_rejects_unknown_verified_document_and_generic_write(api):
    data = linked_evidence(api)
    data["income"][0]["supporting_document_id"] = "missing-document"
    path = f"/credit-requests/{REQUEST}/dti"
    assert api.post(path, {"evidence": data}, UW1).status_code == 422
    response = api.post(
        f"/entities/credit_request/{REQUEST}/facts",
        {"values": {"dti_evidence": '{"evidence": {}}'}, "source": "staff_observed"},
        UW1,
    )
    assert response.status_code == 422
    assert api.get(path, UW1).json()["status"] == "missing"


def test_dti_rejects_unsupported_application_debt_exception(api):
    data = linked_evidence(api)
    del data["debts"][0]["absent_from_credit_report"]
    response = api.post(f"/credit-requests/{REQUEST}/dti", {"evidence": data}, UW1)
    assert response.status_code == 422
