"""Scoped referral and delivered-document evidence without an external send."""

import pytest

APP = "s01-app-1"
REQUEST = "s01-cr-1"
PERSON = "s01-party-1"
OFFICER = "u-officer"
PATH = f"/applications/{APP}/respa-referrals"


@pytest.mark.operation("respa_referral.record", "respa_referral.record_delivery", "respa_referral.list")
def test_respa_referral_exact_event_lineage_and_roles(api):
    doc = api.post("/documents", {"document_type": "other", "source": "Fictional referral"}, OFFICER).json()[
        "document_id"
    ]
    body = {
        "credit_request_id": REQUEST,
        "recipient_party_id": PERSON,
        "provider_party_id": "inst-party-appraiser",
        "referral_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc,
        "relationship_evidence": "25 percent interest",
        "required_use": False,
    }
    created = api.post(PATH, body, OFFICER)
    assert created.status_code == 200, created.text
    referral = created.json()["referral_event_id"]
    assert api.post(PATH, body, OFFICER).json()["referral_event_id"] == referral
    proof = {
        "referral_event_id": referral,
        "document_id": doc,
        "delivered_at": "2027-03-01T07:59:00-06:00",
        "relationship_disclosed": True,
        "charge_estimate_disclosed": True,
        "separate_paper": True,
    }
    saved = api.post(PATH + "/delivery", proof, OFFICER)
    assert saved.status_code == 200, saved.text
    assert api.post(PATH + "/delivery", proof, OFFICER).json() == saved.json()
    assert api.post(PATH + "/delivery", proof, "u-exam").status_code == 403
    listed = api.get(PATH, "u-exam")
    assert listed.status_code == 200 and listed.json()["items"][0]["status"] == "review"


def test_respa_referral_rejects_cross_scope_and_missing_delivery(api):
    doc = api.post("/documents", {"document_type": "other", "source": "Fictional referral"}, OFFICER).json()[
        "document_id"
    ]
    body = {
        "credit_request_id": REQUEST,
        "recipient_party_id": PERSON,
        "provider_party_id": "inst-party-appraiser",
        "referral_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc,
        "relationship_evidence": "25 percent interest",
        "required_use": False,
    }
    assert api.post(PATH, {**body, "credit_request_id": "missing"}, OFFICER).status_code == 404
    made = api.post(PATH, body, OFFICER).json()["referral_event_id"]
    proof = {
        "referral_event_id": made,
        "document_id": "missing",
        "delivered_at": "2027-03-01T07:59:00-06:00",
        "relationship_disclosed": True,
        "charge_estimate_disclosed": True,
        "separate_paper": True,
    }
    assert api.post(PATH + "/delivery", proof, OFFICER).status_code == 422
    listing = api.get(PATH, OFFICER).json()["items"]
    assert listing[0]["status"] in ("open", "review")
