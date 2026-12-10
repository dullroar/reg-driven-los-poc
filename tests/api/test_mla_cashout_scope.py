"""A mixed tractor purchase and cash advance must match the real allocation and lien."""

import pytest

from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


@pytest.mark.spec("AT-56")
def test_mla_cashout_tractor_allocation_and_lien_match(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "14000.00", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {
                    "use_of_proceeds": "machinery_equipment",
                    "amount": "12000.00",
                    "purpose_class": "personal_family_household",
                },
                {"use_of_proceeds": "other", "amount": "2000.00", "purpose_class": "personal_family_household"},
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    item = api.post(
        f"/credit-requests/{request}/collateral",
        {
            "collateral": {"collateral_type": "equipment", "state": "IA", "has_structure": "N"},
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert item.status_code == 200, item.text
    asset = item.json()["collateral_id"]
    rows = api.get(f"/applications/{APP}", OFFICER).json()["credit_requests"]
    purposes = next(r for r in rows if r["credit_request_id"] == request)["purposes"]
    alloc = next(p for p in purposes if p["use_of_proceeds"] == "machinery_equipment")["purpose_allocation_id"]
    assert (
        api.post(
            f"/entities/purpose_allocation/{alloc}/facts",
            {"values": {"property_improved_or_acquired": asset}, "source": "document"},
            OFFICER,
        ).status_code
        == 200
    )
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    body = {
        "purpose": "personal_property_purchase",
        "financed_object": asset,
        "secured_object": asset,
        "cash_out": True,
        "consumer_credit": True,
        "reg_z_disclosures_apply": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional tractor purchase and separate cash allocation",
    }
    assert api.post(path + "/transaction", {**body, "secured_object": "unrelated"}, OFFICER).status_code == 200
    order = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional reviewed active duty order",
    }
    assert api.post(path + "/own-status", order, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
    assert api.post(path + "/transaction", body, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "covered"
    assert (
        api.post(
            f"/entities/purpose_allocation/{alloc}/facts",
            {
                "values": {"property_improved_or_acquired": "other"},
                "source": "document",
                "change_reason": "Corrected asset",
            },
            OFFICER,
        ).status_code
        == 200
    )
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
