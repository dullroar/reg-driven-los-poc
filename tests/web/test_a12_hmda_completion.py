"""The HMDA screens record evidence of acts already performed."""

from tests.web.conftest import sign_in
from tests.web.test_reports import COMPLIANCE, reportable_final_action


def test_hmda_completion_external_evidence_visible_to_examiner(client, db_path):
    reportable_final_action(client, db_path)
    changed = client.post("/api/v1/clock", json={"now": "2028-03-03T09:00:00-06:00"}, headers={"X-LOS-User": "u-admin"})
    assert changed.status_code == 200
    sign_in(client, COMPLIANCE)
    page = client.get("/reports/hmda")
    assert "Record an external submission already made" in page.text
    assert "It does not send a filing" in page.text
    response = client.post(
        "/reports/hmda/2027/external-submission",
        data={
            "submitted_at": "2028-02-28T09:00:00-06:00",
            "issuing_agency": "Fictional regulator",
            "acknowledgment": "DEMO-ACK",
            "certifier": "Demo certifier",
            "supporting_document": "Demo document",
        },
    )
    assert response.status_code == 303, response.text
    assert "DEMO-ACK" in client.get("/reports/hmda").text
    sign_in(client, "u-exam")
    page = client.get("/reports/hmda")
    assert "DEMO-ACK" in page.text
    assert "Record an external submission already made" not in page.text
    assert client.post("/reports/hmda/2027/external-submission", data={}).status_code == 403
