"""Application lists are available through operations without the screens."""

import pytest


@pytest.mark.operation("applications.recorded_items")
def test_documents_list_operation(api):
    response = api.get("/applications/s01-app-1/recorded-items", user="u-officer")
    assert response.status_code == 200
    assert {"fees", "documents", "verification_requests", "policies", "loans"} <= response.json().keys()


@pytest.mark.operation("applications.party_contacts")
def test_contact_operation_preserves_examiner_staff_reads(api):
    path = "/applications/s01-app-1/party-contacts"
    response = api.get(path, user="u-csr")
    assert response.status_code == 200
    assert any(
        address.get("line1") == "100 Example Lane"
        for party in response.json()["parties"]
        for address in party["addresses"]
    )
    examiner = api.get(path, user="u-exam")
    assert examiner.status_code == 200
    assert examiner.json() == response.json()
    assert api.get(path, user="u-officer").status_code == 403
