"""A compensation record is scoped evidence, not a kickback conclusion."""

import pytest

from tests.api.test_respa_referral_draft import APP, OFFICER, PATH, PERSON, REQUEST


@pytest.mark.parametrize("amount", ["0.00", "125.50"])
@pytest.mark.operation("respa_referral.record_compensation")
def test_respa_referral_compensation_scope_and_examiner(api, amount):
    def doc(source):
        response = api.post("/documents", {"document_type": "other", "source": source}, OFFICER)
        return response.json()["document_id"]

    referral_doc = doc("Fictional referral")
    compensation_doc = doc("Fictional compensation ledger")
    body = {
        "credit_request_id": REQUEST,
        "recipient_party_id": PERSON,
        "provider_party_id": "inst-party-appraiser",
        "referral_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": referral_doc,
        "relationship_evidence": "25 percent interest",
        "required_use": False,
    }
    ref = api.post(PATH, body, OFFICER).json()["referral_event_id"]
    data = {
        "referral_event_id": ref,
        "credit_request_id": REQUEST,
        "provider_party_id": "inst-party-appraiser",
        "amount": amount,
        "source_document_id": compensation_doc,
    }
    result = api.post(PATH + "/compensation", data, OFFICER)
    assert result.status_code == 200, result.text
    assert api.post(PATH + "/compensation", data, OFFICER).json() == result.json()
    assert api.post(PATH + "/compensation", data, "u-exam").status_code == 403
    item = api.get(PATH, "u-exam").json()["items"][0]
    assert item["compensation"][0]["amount"] == amount
    assert item["compensation"][0]["source_document_id"] == compensation_doc
    assert item["compensation"][0]["recorded_by"] == OFFICER
    assert item["status"] == "review"
    for wrong in (
        {"credit_request_id": "other"},
        {"provider_party_id": "other"},
        {"source_document_id": "missing"},
        {"source_document_id": referral_doc},
        {"amount": "-1.00"},
    ):
        assert api.post(PATH + "/compensation", {**data, **wrong}, OFFICER).status_code in (404, 422)
    assert api.post(PATH.replace(APP, "other-app") + "/compensation", data, OFFICER).status_code == 404
