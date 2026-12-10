"""Fictional exact mixed consumer loan; preserves live C05 proof for C06 tests."""

from decimal import Decimal

from tests.api.test_mla_coverage_draft import OFFICER, doc


def mixed_equipment_request(api, app, principal):
    cash = Decimal("2000.00")
    financed = Decimal(principal) - cash
    allocations = [
        {
            "use_of_proceeds": use,
            "amount": str(amount),
            "purpose_class": "personal_family_household",
        }
        for use, amount in (("machinery_equipment", financed), ("other", cash))
    ]
    made = api.post(
        f"/applications/{app}/credit-requests",
        {
            "facts": {"requested_amount": principal, "credit_form": "closed_end", "product_id": "other"},
            "purposes": allocations,
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    item = api.post(
        f"/credit-requests/{request}/collateral",
        {
            "collateral": {"collateral_type": "equipment", "state": "IA", "county_fips": "19169", "has_structure": "N"},
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert item.status_code == 200, item.text
    asset = item.json()["collateral_id"]
    app_row = api.get(f"/applications/{app}", OFFICER).json()
    request_row = next(x for x in app_row["credit_requests"] if x["credit_request_id"] == request)
    allocation = next(x for x in request_row["purposes"] if x["use_of_proceeds"] == "machinery_equipment")
    changed = api.post(
        f"/entities/purpose_allocation/{allocation['purpose_allocation_id']}/facts",
        {"values": {"property_improved_or_acquired": asset}, "source": "document"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    path = f"/applications/{app}/credit-requests/{request}/mla"
    tx = {
        "purpose": "personal_property_purchase",
        "financed_object": asset,
        "secured_object": asset,
        "cash_out": True,
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional tractor purchase, exact separate cash allocation and financed charge",
    }
    reviewed = api.post(path + "/transaction", tx, OFFICER)
    assert reviewed.status_code == 200, reviewed.text
    return request, path
