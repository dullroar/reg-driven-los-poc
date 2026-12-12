"""AT-41: guarantee signatures need independent request-specific evidence."""

import pytest

from tests.api.test_relationships import borrower, credit_request, new_application, ok, other_party, relate


def setup_guarantee(api, *, entity=False):
    app = new_application(api)
    protected = borrower(
        api,
        app,
        {
            "party_kind": "legal_entity" if entity else "individual",
            "legal_name": "Applicant",
            "existing_exposure": "2000000",
        },
    )
    request = credit_request(api, app, "2000000")
    provider = other_party(api, {"party_kind": "individual", "legal_name": "Provider", "existing_exposure": "0"})
    fact = ok(api.get(f"/entities/party/{provider}/facts", "u-officer"))["facts"]["existing_exposure"]["fact_id"]
    doc = ok(api.post("/documents", {"document_type": "tax_return", "source": "applicant"}, "u-officer"))["document_id"]
    values = {
        "covered_amount": "500000",
        "effective_date": "2026-01-01",
        "document_id": doc,
        "coverage_base": {
            "obligation_id": request,
            "outstanding_amount": "2000000",
            "as_of": "2026-01-01",
            "provider_exposure_fact_id": fact,
            "already_in_provider_exposure": False,
        },
        "signature_basis": "needed_additional_party",
        "signature_evidence": {
            "document_id": doc,
            "applicant_qualifies": False,
            "additional_liability_needed": True,
            "applicant_selected_provider": True,
            "creditor_required": True,
            "business_role": None,
            "relationship": "none",
        },
    }
    return (
        app,
        protected,
        provider,
        {
            "credit_request_id": request,
            "provider_party_id": provider,
            "protected_party_id": protected,
            "values": values,
        },
    )


def send(api, app, body):
    return api.post(f"/applications/{app}/guarantees", body, "u-officer")


@pytest.mark.spec("AT-41")
@pytest.mark.operation("guarantees.record", "guarantees.list")
@pytest.mark.parametrize("reverse", [False, True])
def test_guarantee_creditor_cannot_require_a_spouse_for_additional_liability(api, reverse):
    app, protected, provider, body = setup_guarantee(api)
    first, second = (protected, provider) if reverse else (provider, protected)
    ok(relate(api, first, second, {"relationship_type": "spouse_of"}))
    body["values"]["signature_evidence"]["relationship"] = "spouse"
    assert send(api, app, body).status_code == 422
    assert ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"] == []


@pytest.mark.spec("AT-41")
@pytest.mark.operation("guarantees.record")
def test_guarantee_applicant_can_volunteer_spouse_when_additional_liability_needed(api):
    app, protected, provider, body = setup_guarantee(api)
    ok(relate(api, protected, provider, {"relationship_type": "spouse_of"}))
    body["values"]["signature_evidence"].update(relationship="spouse", creditor_required=False)
    assert send(api, app, body).status_code == 200


@pytest.mark.spec("AT-41")
@pytest.mark.operation("guarantees.record")
def test_guarantee_qualified_individual_cannot_be_required_to_add_third_party(api):
    app, _, _, body = setup_guarantee(api)
    body["values"]["signature_evidence"].update(applicant_qualifies=True, additional_liability_needed=False)
    assert send(api, app, body).status_code == 422


@pytest.mark.spec("AT-41")
@pytest.mark.operation("guarantees.record", "guarantees.list")
def test_guarantee_business_officer_allowed_but_officers_spouse_not_automatically_required(api):
    app, protected, provider, body = setup_guarantee(api, entity=True)
    ok(relate(api, provider, protected, {"relationship_type": "officer_of"}))
    body["values"]["signature_basis"] = "permitted_business_relationship"
    body["values"]["signature_evidence"].update(
        business_role="officer", applicant_qualifies=True, additional_liability_needed=False
    )
    assert send(api, app, body).status_code == 200
    spouse = other_party(api, {"party_kind": "individual", "legal_name": "Officer spouse", "existing_exposure": "0"})
    ok(relate(api, spouse, provider, {"relationship_type": "spouse_of"}))
    spouse_fact = ok(api.get(f"/entities/party/{spouse}/facts", "u-officer"))["facts"]["existing_exposure"]["fact_id"]
    body["provider_party_id"] = spouse
    body["values"]["coverage_base"]["provider_exposure_fact_id"] = spouse_fact
    assert send(api, app, body).status_code == 422
    assert len(ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"]) == 1


@pytest.mark.spec("AT-41")
@pytest.mark.operation("guarantees.record", "guarantees.list")
def test_guarantee_security_only_is_not_a_guarantee(api):
    app, _, _, body = setup_guarantee(api)
    body["values"]["signature_basis"] = "security_only"
    assert send(api, app, body).status_code == 422
    assert ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"] == []
