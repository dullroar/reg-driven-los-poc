"""A documented material purpose change reopens the actual AR-20 determination."""

import pytest

from tests.api.respa_fixture import attest_home


@pytest.mark.spec("AT-47")
def test_respa_mixed_entity_consumer_then_stale_purpose_is_indeterminate(api):
    app, officer = "s01-app-1", "u-officer"
    changed = api.post(
        "/entities/party/s01-party-1/facts",
        {
            "values": {"party_kind": "legal_entity", "entity_type": "corporation"},
            "source": "document",
            "change_reason": "Fictional borrower entity",
        },
        officer,
    )
    assert changed.status_code == 200, changed.text
    created = api.post(
        f"/applications/{app}/credit-requests",
        {
            "facts": {"requested_amount": "250000", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {"amount": "240000", "purpose_class": "personal_family_household", "use_of_proceeds": "other"},
                {"amount": "10000", "purpose_class": "agricultural", "use_of_proceeds": "other"},
            ],
        },
        officer,
    )
    assert created.status_code == 200, created.text
    request = created.json()["credit_request_id"]
    secured = api.post(
        f"/credit-requests/{request}/collateral",
        {
            "collateral": {
                "collateral_type": "dwelling_1_4",
                "has_structure": "Y",
                "residential_units": "1",
                "state": "IA",
            },
            "link": {"lien_position": "1"},
        },
        officer,
    )
    assert secured.status_code == 200, secured.text
    link, col = secured.json()["collateral_link_id"], secured.json()["collateral_id"]
    attest_home(api, app, request, link, col, officer, "2027-02-27")
    recorded = api.post(
        f"/credit-requests/{request}/purpose-analysis",
        {"conclusion": "consumer", "reasons": "The home is the primary use of proceeds."},
        officer,
    )
    assert recorded.status_code == 200, recorded.text
    rows = api.get(f"/applications/{app}/determinations", officer).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-20" and r["subject_id"] == request)["outcome"] == "covered"
    app_data = api.get(f"/applications/{app}", officer).json()
    target = next(r for r in app_data["credit_requests"] if r["credit_request_id"] == request)
    allocation_id = next(p["purpose_allocation_id"] for p in target["purposes"] if p["purpose_class"] == "agricultural")
    changed = api.post(
        f"/entities/purpose_allocation/{allocation_id}/facts",
        {"values": {"amount": "20000.00"}, "source": "staff_observed", "change_reason": "Change farm allocation"},
        officer,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{app}/determinations", officer).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-20" and r["subject_id"] == request)["outcome"] == "indeterminate"
