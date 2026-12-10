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


def _run(api, outcome="covered", sent="2027-03-01T07:59:00-06:00", provider="Prairie Benchmark Appraisal LLC"):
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
        "actual_content": f"{provider}; 25 percent interest; estimated charge $100.00 to $200.00.",
        "relationship_text": "25 percent interest",
        "charge_min": "100.00",
        "charge_max": "200.00",
    }
    provided = api.post(PATH + "/delivery", proof, OFFICER)
    assert provided.status_code == (200 if provider == "Prairie Benchmark Appraisal LLC" else 422), provided.text
    rows = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    return next(r for r in rows if r["deadline_rule_id"] == "DL-39")


@pytest.mark.spec("DL-39", "229")
def test_respa_referral_projection_timely(api):
    assert _run(api)["status"] == "met"


def test_respa_referral_projection_late(api):
    assert _run(api, sent="2027-03-01T08:01:00-06:00")["status"] == "missed"


def test_respa_referral_projection_exempt(api):
    assert _run(api, outcome="exempt")["status"] == "not_applicable"


def test_respa_referral_wrong_provider_in_disclosure_is_not_valid(api):
    assert _run(api, provider="Unrelated Provider")["status"] != "met"


@pytest.mark.spec("AT-51", "DL-39", "229")
def test_respa_referral_distinguishes_referred_people_and_required_lender_route(api):
    first = _run(api)
    added = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {"party_kind": "individual", "legal_name": "Synthetic Second Applicant"},
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert added.status_code == 200, added.text
    doc = api.post(
        "/documents", {"document_type": "other", "source": "Synthetic lender referral instructions"}, OFFICER
    ).json()["document_id"]
    referral = api.post(
        PATH,
        {
            "credit_request_id": REQUEST,
            "recipient_party_id": added.json()["party_id"],
            "provider_party_id": "inst-party-appraiser",
            "referral_at": "2027-03-01T08:05:00-06:00",
            "source_document_id": doc,
            "relationship_evidence": "25 percent interest",
            "required_use": True,
            "referrer_type": "lender",
        },
        OFFICER,
    )
    assert referral.status_code == 200, referral.text
    items = {r["referral_event_id"]: r for r in api.get(PATH, "u-exam").json()["items"]}
    assert len(items) == 2
    assert items[first["trigger_event_id"]]["status"] == "met"
    second = items[referral.json()["referral_event_id"]]
    assert second["status"] == "review"
    assert second["delivery_event_ids"] == []
    assert "timing alternative" in second["status_note"]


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
