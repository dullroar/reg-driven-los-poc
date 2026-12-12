import pytest

from tests.api.test_decisions import REQUEST, UW1
from tests.calc.test_t11_dti import evidence


@pytest.mark.operation("underwriting.record_dti", "underwriting.preview_dti")
@pytest.mark.spec("038")
def test_dti_record_preview_and_request_scope(api):
    path = f"/credit-requests/{REQUEST}/dti"
    response = api.post(path, {"evidence": evidence()}, UW1)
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
    first = api.post(path, {"evidence": evidence()}, UW1).json()
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "987654.00", "applicant_stated")
    current = api.get(path, UW1).json()
    assert current["calculation_id"] == first["calculation_id"]
    assert current["status"] == "stale"
    assert current["stale"] is True
    second = api.post(path, {"evidence": evidence()}, UW1).json()
    assert second["calculation_id"] != first["calculation_id"]
    assert second["status"] == "complete"
