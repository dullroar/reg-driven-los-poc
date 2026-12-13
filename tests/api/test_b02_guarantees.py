"""The guarantee workflow owns scoped records and authenticated writes."""

import copy

import pytest

from tests.api.test_relationships import borrower, credit_request, new_application, ok, other_party


@pytest.mark.operation("guarantees.list")
def test_guarantee_list_is_scoped(api):
    app = new_application(api)
    borrower(api, app, {"party_kind": "individual", "legal_name": "Example Borrower"})
    credit_request(api, app, "2000000")
    result = ok(api.get(f"/applications/{app}/guarantees", "u-officer"))
    assert result["items"] == []


@pytest.mark.operation("guarantees.record")
def test_guarantee_rejects_unproven_coverage_without_a_partial_record(api):
    app = new_application(api)
    protected = borrower(api, app, {"party_kind": "individual", "legal_name": "Example Borrower"})
    request = credit_request(api, app, "2000000")
    provider = other_party(api, {"party_kind": "individual", "legal_name": "Example Provider"})
    response = api.post(
        f"/applications/{app}/guarantees",
        {
            "credit_request_id": request,
            "provider_party_id": provider,
            "protected_party_id": protected,
            "values": {"covered_amount": "500000", "coverage_base": {}},
        },
        "u-officer",
    )
    assert response.status_code == 422, response.text
    assert ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"] == []


@pytest.mark.operation("guarantees.record", "guarantees.change", "guarantees.end", "guarantees.list")
def test_guarantee_record_change_end_and_identity_guard(api):
    app = new_application(api)
    protected = borrower(
        api, app, {"party_kind": "individual", "legal_name": "Example Borrower", "existing_exposure": "2000000"}
    )
    request = credit_request(api, app, "2000000")
    provider = other_party(
        api, {"party_kind": "individual", "legal_name": "Example Provider", "existing_exposure": "0"}
    )
    provider_facts = ok(api.get(f"/entities/party/{provider}/facts", "u-officer"))["facts"]
    doc = ok(api.post("/documents", {"document_type": "tax_return", "source": "applicant"}, "u-officer"))["document_id"]
    body = {
        "credit_request_id": request,
        "provider_party_id": provider,
        "protected_party_id": protected,
        "values": {
            "covered_amount": "500000",
            "effective_date": "2026-01-01",
            "document_id": doc,
            "signature_basis": "voluntary",
            "coverage_base": {
                "obligation_id": request,
                "outstanding_amount": "2000000",
                "as_of": "2026-01-01",
                "provider_exposure_fact_id": provider_facts["existing_exposure"]["fact_id"],
                "already_in_provider_exposure": False,
            },
            "signature_evidence": {
                "document_id": doc,
                "applicant_qualifies": True,
                "additional_liability_needed": False,
                "applicant_selected_provider": True,
                "creditor_required": False,
                "business_role": None,
                "relationship": "none",
            },
        },
    }
    invalid_source = copy.deepcopy(body)
    invalid_source["values"]["coverage_base"]["provider_exposure_fact_id"] = -1
    assert api.post(f"/applications/{app}/guarantees", invalid_source, "u-officer").status_code == 422
    contradicted = copy.deepcopy(body)
    contradicted["values"]["signature_evidence"]["creditor_required"] = True
    assert api.post(f"/applications/{app}/guarantees", contradicted, "u-officer").status_code == 422
    assert ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"] == []
    unneeded = copy.deepcopy(body)
    unneeded["values"]["signature_basis"] = "needed_additional_party"
    unneeded["values"]["signature_evidence"]["creditor_required"] = True
    assert api.post(f"/applications/{app}/guarantees", unneeded, "u-officer").status_code == 422
    false_business = copy.deepcopy(body)
    false_business["values"]["signature_basis"] = "permitted_business_relationship"
    false_business["values"]["signature_evidence"]["business_role"] = "officer"
    assert api.post(f"/applications/{app}/guarantees", false_business, "u-officer").status_code == 422
    result = ok(api.post(f"/applications/{app}/guarantees", body, "u-officer"))
    guarantee = result["guarantee_id"]
    replay = ok(api.post(f"/applications/{app}/guarantees", body, "u-officer"))
    assert replay["guarantee_id"] == guarantee
    bypass = api.post(
        f"/entities/credit_enhancement/{guarantee}/facts",
        {"values": {"covered_amount": "1"}, "source": "staff_observed", "change_reason": "Bypass"},
        "u-officer",
    )
    assert bypass.status_code == 422
    items = ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"]
    assert len(items) == 1 and items[0]["guarantee_id"] == guarantee
    path = f"/applications/{app}/guarantees/{guarantee}"
    protected_facts = ok(api.get(f"/entities/party/{protected}/facts", "u-officer"))["facts"]
    assessment = {
        "decision_reference": "counterfactual memo section 2",
        "terms_reference": "memo schedule A",
        "document_id": doc,
        "assessed_without_guarantee": True,
        "same_basic_terms": True,
        "as_of": "2026-01-01",
        "protected_exposure_fact_id": protected_facts["existing_exposure"]["fact_id"],
    }
    exception = {"values": {"same_terms_evidence": assessment}, "reason": "Review completed"}
    assert api.post(path + "/change", exception, "u-officer").status_code == 422
    ok(api.post(path + "/change", exception, "u-uw1"))
    history = ok(api.get(f"/entities/credit_enhancement/{guarantee}/facts", "u-officer"))["facts"]
    assert history["same_terms_evidence"]["collected_by"] == "u-uw1"
    assert history["same_terms_evidence"]["supporting_document_id"] == doc
    federal = {
        "document_id": doc,
        "authority_reference": "document page 3",
        "full_faith_and_credit": True,
        "terms_compliance_established": True,
        "unenforceability_evidence": False,
        "covers_attributable_portion": True,
        "as_of": "2026-01-01",
    }
    invalid_federal = dict(federal, terms_compliance_established=False)
    assert (
        api.post(
            path + "/change", {"values": {"federal_exclusion_evidence": invalid_federal}, "reason": "Review"}, "u-uw1"
        ).status_code
        == 422
    )
    ok(
        api.post(
            path + "/change", {"values": {"federal_exclusion_evidence": federal}, "reason": "Review completed"}, "u-uw1"
        )
    )
    ok(api.post(path + "/change", {"values": {"conditions": "Changed terms"}, "reason": "New agreement"}, "u-officer"))
    ok(
        api.post(
            f"/entities/party/{provider}/facts",
            {"values": {"existing_exposure": "10"}, "source": "staff_observed", "change_reason": "Updated exposure"},
            "u-officer",
        )
    )
    stale_change = api.post(path + "/change", {"values": {"conditions": "New"}, "reason": "New terms"}, "u-officer")
    assert stale_change.status_code == 422
    ok(api.post(path + "/end", {"end_date": "2026-02-01", "reason": "Released"}, "u-officer"))
    assert ok(api.get(f"/applications/{app}/guarantees", "u-officer"))["items"][0]["end_date"] == "2026-02-01"
    bad = api.post(
        path + "/change", {"values": {"provider_party_id": protected}, "reason": "Change party"}, "u-officer"
    )
    assert bad.status_code == 422


@pytest.mark.operation("guarantees.record", "guarantees.list", "applications.add_child")
def test_guarantee_scope_and_generic_child_guard(api):
    app = new_application(api)
    protected = borrower(api, app, {"party_kind": "individual", "legal_name": "Borrower"})
    request = credit_request(api, app, "2000000")
    provider = other_party(api, {"party_kind": "individual", "legal_name": "Provider"})
    other = new_application(api)
    payload = {
        "credit_request_id": request,
        "provider_party_id": provider,
        "protected_party_id": protected,
        "values": {"covered_amount": "500000", "coverage_base": {}},
    }
    assert api.post(f"/applications/{other}/guarantees", payload, "u-officer").status_code == 422
    assert api.post(f"/applications/{app}/guarantees", payload, "u-exam").status_code == 403
    assert ok(api.get(f"/applications/{app}/guarantees", "u-exam"))["items"] == []
    response = api.post(
        f"/entities/credit_request/{request}/children/credit_enhancement",
        {"values": {}, "source": "staff_observed"},
        "u-officer",
    )
    assert response.status_code == 400


@pytest.mark.operation("guarantees.record", "determinations.run", "determinations.get", "gates.check")
def test_included_guarantee_conflict_is_visible_and_blocks_provider_decision(api):
    from tests.api.test_relationships import determination

    provider_app = new_application(api)
    provider = borrower(
        api, provider_app, {"party_kind": "individual", "legal_name": "Provider", "existing_exposure": "10000000"}
    )
    credit_request(api, provider_app, "1000000")
    protected_app = new_application(api)
    protected = borrower(
        api, protected_app, {"party_kind": "individual", "legal_name": "Protected", "existing_exposure": "20000000"}
    )
    request = credit_request(api, protected_app, "20000000")
    exposure = ok(api.get(f"/entities/party/{provider}/facts", "u-officer"))["facts"]["existing_exposure"]
    doc = ok(api.post("/documents", {"document_type": "tax_return", "source": "applicant"}, "u-officer"))["document_id"]
    body = {
        "credit_request_id": request,
        "provider_party_id": provider,
        "protected_party_id": protected,
        "values": {
            "covered_amount": "15000000",
            "effective_date": "2026-01-01",
            "document_id": doc,
            "signature_basis": "voluntary",
            "coverage_base": {
                "obligation_id": request,
                "outstanding_amount": "20000000",
                "as_of": "2027-03-01",
                "provider_exposure_fact_id": exposure["fact_id"],
                "already_in_provider_exposure": True,
            },
            "signature_evidence": {
                "document_id": doc,
                "applicant_qualifies": True,
                "additional_liability_needed": False,
                "applicant_selected_provider": True,
                "creditor_required": False,
                "business_role": None,
                "relationship": "none",
            },
        },
    }
    ok(api.post(f"/applications/{protected_app}/guarantees", body, "u-officer"))
    ok(api.post(f"/applications/{provider_app}/determinations/run", {}, "u-officer"))
    result = determination(api, provider_app, "AR-15")
    assert result["outcome"] == "indeterminate"
    assert "15000000" in result["rationale"] and "10000000" in result["rationale"]
    gate = ok(api.get(f"/applications/{provider_app}/gates/G-03", "u-officer"))
    blocker = next(item for item in gate["blockers"] if item["code"] == "AR-15_INDETERMINATE")
    assert "15000000" in blocker["text"] and "10000000" in blocker["text"]
    assert "Review the conflict" in blocker["text"]
