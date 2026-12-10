"""Focused test-first draft: exact ordinary referral timing, no external send."""

import pytest

from tests.api.respa_fixture import attest_home
from tests.api.test_respa_referral_draft import APP, OFFICER, PATH, PERSON, REQUEST


def _coverage(api, outcome):
    if outcome == "covered":
        attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-27")
        return REQUEST
    result = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "150000.00", "credit_form": "closed_end", "product_id": "operating_line"},
            "purposes": [
                {"use_of_proceeds": "operating_inputs", "amount": "150000.00", "purpose_class": "agricultural"}
            ],
        },
        OFFICER,
    )
    assert result.status_code == 200, result.text
    req = result.json()["credit_request_id"]
    assert api.post(f"/applications/{APP}/determinations/run", {}, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert any(row["rule_id"] == "AR-20" and row["subject_id"] == req and row["outcome"] == "exempt" for row in rows)
    return req


def _run(api, outcome="covered", sent="2027-03-01T07:59:00-06:00"):
    req = _coverage(api, outcome)
    doc = api.post("/documents", {"document_type": "other", "source": "Fictional signed disclosure"}, OFFICER).json()[
        "document_id"
    ]
    body = {
        "credit_request_id": req,
        "recipient_party_id": PERSON,
        "provider_party_id": "inst-party-appraiser",
        "referral_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc,
        "relationship_evidence": "25 percent interest",
        "required_use": False,
        "referrer_type": "other",
    }
    referral = api.post(PATH, body, OFFICER)
    assert referral.status_code == 200, referral.text
    delivery_doc = api.post(
        "/documents", {"document_type": "other", "source": "Fictional provision receipt"}, OFFICER
    ).json()["document_id"]
    proof = {
        "referral_event_id": referral.json()["referral_event_id"],
        "document_id": doc,
        "delivered_at": sent,
        "relationship_disclosed": True,
        "charge_estimate_disclosed": True,
        "separate_paper": True,
        "delivery_evidence_document_id": delivery_doc,
        "delivery_method": "in_person",
        "actual_content": "25 percent interest; estimated charge $100.00 to $200.00.",
        "relationship_text": "25 percent interest",
        "charge_min": "100.00",
        "charge_max": "200.00",
    }
    provided = api.post(PATH + "/delivery", proof, OFFICER)
    assert provided.status_code == 200, provided.text
    rows = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    return next(r for r in rows if r["deadline_rule_id"] == "DL-39")


def test_respa_referral_projection_timely(api):
    assert _run(api)["status"] == "met"


def test_respa_referral_projection_late(api):
    assert _run(api, sent="2027-03-01T08:01:00-06:00")["status"] == "missed"


def test_respa_referral_projection_exempt(api):
    assert _run(api, outcome="exempt")["status"] == "not_applicable"


@pytest.mark.operation("respa_referral.preview")
@pytest.mark.spec("N-18")
def test_respa_referral_preview_does_not_change_the_recorded_disposition(api):
    row = _run(api)
    preview = api.get(f"{PATH}/{row['trigger_event_id']}/summary", "u-exam")
    assert preview.status_code == 200, preview.text
    assert preview.json()["mode"] == "simulation"
    assert preview.json()["content"].strip().endswith("This is not the official form.")
    found = api.get(PATH, "u-exam").json()["items"][0]
    assert found["status"] == "met" and found["satisfied_by_event_id"] == row["satisfied_by_event_id"]
