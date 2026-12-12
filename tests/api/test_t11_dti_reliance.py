"""The credit decision and register use the same reviewed DTI calculation."""

import pytest
from starlette.testclient import TestClient

from los.reports import hmda, hmda_fig_rows
from los.reports.hmda_register_evidence import Evidence
from los.runtime import close_runtime
from los.web.app import create_app
from tests.api.conftest import REFERENCE_DIR
from tests.api.test_decisions import APP, OFFICER, REQUEST, UW1, prepare, runtime, set_fact, set_status
from tests.api.test_t11_dti import linked_evidence
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text


@pytest.mark.spec("AT-89")
def test_dti_is_not_reported_when_an_application_is_withdrawn_before_decision(api, db_path):
    result = api.post(f"/credit-requests/{REQUEST}/dti", {"evidence": linked_evidence(api)}, UW1)
    assert result.status_code == 200, result.text
    assert result.json()["dti_percent"] == "35.00"
    withdrawal = api.post(f"/applications/{APP}/withdraw", {}, OFFICER)
    assert withdrawal.status_code == 200, withdrawal.text
    assert withdrawal.json()["status"] == "withdrawn"

    rt = runtime(db_path)
    try:
        slots = hmda_fig_rows.applicant_slots(rt, APP, hmda.fact_value)
        cells = hmda_fig_rows.fig_values(rt, APP, slots, "4", hmda.fact_value, credit_request_id=REQUEST)
        assert cells["80"] == ["NA", ""]
    finally:
        close_runtime(rt)


@pytest.mark.spec("038", "080")
def test_dti_decision_reports_its_reviewed_version_and_the_page_explains_exclusion(api, db_path):
    set_status(db_path, "underwriting")
    prepare(db_path)
    evidence = linked_evidence(api)
    evidence["income"].append(
        {
            "description": "Unverified second job",
            "amount": "500",
            "months": 1,
            "source": "Applicant statement",
            "verification": "unverified",
        }
    )
    result = api.post(f"/credit-requests/{REQUEST}/dti", {"evidence": evidence}, UW1)
    assert result.status_code == 200, result.text
    preview = result.json()
    assert preview["dti_percent"] == "35.00"
    assert preview["residual_income"] == "3900.00"

    with TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False) as client:
        sign_in(client, UW1)
        page = client.get(f"/applications/{APP}/decision")
        assert page.status_code == 200, page.text
        text = visible_text(page.text)
        assert "Unverified second job" in text
        assert "source is not verified" in text
        assert "35.00%" in text
        assert "3,900.00" in text

    decision_body = {"decision": "deny", "risk_rating": 7, "reasons": ["repayment_capacity"]}
    calculation_id = preview["calculation_id"]
    ref = f"/applications/{APP}/decision"
    wrong = api.post(ref, {**decision_body, "dti_reliance": {REQUEST: calculation_id + 1}}, UW1)
    assert wrong.status_code == 422, wrong.text
    decided = api.post(ref, {**decision_body, "dti_reliance": {REQUEST: calculation_id}}, UW1)
    assert decided.status_code == 200, decided.text
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "900000", "applicant_stated")
    assert api.get(f"/credit-requests/{REQUEST}/dti", UW1).json()["status"] == "stale"
    filed = api.get(ref, UW1).json()["dti_reliance"][REQUEST]
    assert filed == {"used": True, "calculation_id": calculation_id, "percent": "35.00"}

    rt = runtime(db_path)
    try:
        slots = hmda_fig_rows.applicant_slots(rt, APP, hmda.fact_value)
        source = Evidence()
        cells = hmda_fig_rows.fig_values(
            rt, APP, slots, "3", hmda.fact_value, credit_request_id=REQUEST, evidence=source
        )
        assert cells["80"] == ["35.00", ""]
        assert {"kind": "fact", "id": calculation_id, "name": "debt_to_income_evidence"} in source.source()["fig:80"]
        assert hmda_fig_rows.fig_values(rt, APP, slots, "4", hmda.fact_value, credit_request_id=REQUEST)["80"] == [
            "NA",
            "",
        ]
    finally:
        close_runtime(rt)
