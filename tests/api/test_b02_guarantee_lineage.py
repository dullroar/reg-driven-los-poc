"""A guarantee on one application affects the identified provider's other application."""

from decimal import Decimal

import pytest

from tests.api.test_relationships import borrower, credit_request, determination, new_application, ok

OFFICER = "u-officer"


def _party(api, app, name, exposure):
    return borrower(api, app, {"party_kind": "individual", "legal_name": name, "existing_exposure": exposure})


def _exposure_id(api, party):
    facts = ok(api.get(f"/entities/party/{party}/facts", OFFICER))["facts"]
    return str(facts["existing_exposure"]["fact_id"])


def _total(result):
    return Decimal(result["details"]["borrower_total"])


@pytest.mark.spec("027", "AT-42")
@pytest.mark.operation("guarantees.record", "guarantees.change", "guarantees.end")
def test_guarantee_changed_and_ended_in_one_application_refreshes_the_providers_other_application(api):
    provider_app = new_application(api)
    provider = _party(api, provider_app, "Example guarantee provider", "10000000")
    credit_request(api, provider_app, "1000000")
    initial = determination(api, provider_app, "AR-15")
    assert initial["outcome"] == "within_limit"
    assert _total(initial) == Decimal("11000000")

    obligor_app = new_application(api)
    obligor = _party(api, obligor_app, "Example protected obligor", "2000000")
    obligation = credit_request(api, obligor_app, "2000000")
    doc = ok(api.post("/documents", {"document_type": "other", "source": "fictional loan file"}, OFFICER))[
        "document_id"
    ]
    coverage = {
        "obligation_id": obligation,
        "outstanding_amount": "2000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": _exposure_id(api, provider),
        "already_in_provider_exposure": False,
    }
    prefix = f"/applications/{obligor_app}/guarantees"
    body = {
        "credit_request_id": obligation,
        "provider_party_id": provider,
        "protected_party_id": obligor,
        "values": {
            "covered_amount": "500000",
            "effective_date": "2027-02-28",
            "document_id": doc,
            "conditions": "Bounded documented liability",
            "signature_basis": "voluntary",
            "coverage_base": coverage,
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
    contradictions = (
        {"covered_percent": "0.10"},
        {"covered_amount": "2500000"},
        {"coverage_base": {**coverage, "as_of": "2027-03-02"}},
        {
            "signature_basis": "unknown",
            "signature_evidence": {**body["values"]["signature_evidence"], "creditor_required": True},
        },
    )
    for invalid in contradictions:
        response = api.post(prefix, {**body, "values": {**body["values"], **invalid}}, OFFICER)
        assert response.status_code == 422, response.text
    assert ok(api.get(prefix, OFFICER))["items"] == []
    result = ok(api.post(prefix, body, OFFICER))
    guarantee = result["guarantee_id"]
    generic = f"/entities/credit_enhancement/{guarantee}/facts"
    assert api.get(prefix, "u-admin").status_code == 403
    assert api.get(generic, "u-admin").status_code == 404
    assert api.get(f"{generic}/coverage_base/history", "u-admin").status_code == 404
    assert ok(api.get(generic, "u-exam"))["facts"]["document_id"]["value"] == doc
    partial = determination(api, provider_app, "AR-15")
    assert _total(partial) == Decimal("11500000")
    assert partial["details"]["attributed_party_ids"] == [obligor]
    assert f"credit_enhancement:{guarantee}:coverage_base" in partial["facts_read"]
    assert partial["determination_id"] != initial["determination_id"]

    ok(
        api.post(
            f"/entities/party/{provider}/facts",
            {
                "source": "staff_observed",
                "values": {"existing_exposure": "10050000"},
                "change_reason": "New aggregate source version",
            },
            OFFICER,
        )
    )
    stale = determination(api, provider_app, "AR-15")
    assert stale["outcome"] == "indeterminate"
    assert f"credit_enhancement:{guarantee}:coverage_base" in stale["missing_facts"]

    coverage["provider_exposure_fact_id"] = _exposure_id(api, provider)
    ok(
        api.post(
            f"{prefix}/{guarantee}/change",
            {
                "values": {"covered_amount": "250000", "coverage_base": coverage},
                "reason": "New scoped evidence and reviewed aggregate",
            },
            OFFICER,
        )
    )
    changed = determination(api, provider_app, "AR-15")
    assert _total(changed) == Decimal("11300000")
    assert changed["determination_id"] != partial["determination_id"]
    ok(
        api.post(
            f"{prefix}/{guarantee}/end",
            {"end_date": "2027-03-01", "reason": "Release took effect today"},
            OFFICER,
        )
    )
    ended = determination(api, provider_app, "AR-15")
    assert _total(ended) == Decimal("11050000")
    assert ended["details"]["attributed_party_ids"] == []
    old = ok(api.get(f"/determinations/{partial['determination_id']}", OFFICER))
    assert _total(old) == Decimal("11500000")
    assert old["superseded_at"] is not None
