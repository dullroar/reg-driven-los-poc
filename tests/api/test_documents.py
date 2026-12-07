"""Document records and the verification request gate."""

import pytest


@pytest.mark.spec("G-02")
@pytest.mark.operation("documents.record", "documents.request_verification")
def test_document_and_verification_request(api):
    user = "u-officer"
    doc = api.post("/documents", {"document_type": "tax_return", "source": "applicant"}, user)
    assert doc.status_code == 200, doc.text
    facts = api.get(f"/entities/document/{doc.json()['document_id']}/facts", user).json()["facts"]
    assert facts["document_type"]["value"] == "tax_return"
    result = api.post(
        "/applications/s01-app-1/verification-requests",
        {"credit_request_id": "s01-cr-1", "document_type": "tax_return"},
        user,
    )
    assert result.status_code == 409
    assert result.json()["error"]["code"] == "gate_blocked"
    from tests.api.test_reports import determine

    determine(api, "AR-04", "not_covered")
    accepted = api.post(
        "/applications/s01-app-1/verification-requests",
        {"credit_request_id": "s01-cr-1", "document_type": "tax_return"},
        user,
    )
    assert accepted.status_code == 200, accepted.text
    events = api.get("/applications/s01-app-1/events", user).json()["items"]
    assert [event["event_id"] for event in events if event["event_type"] == "verification_documents_requested"] == [
        accepted.json()["event_id"]
    ]
