"""A scoped documentary purchase attestation does not infer a purchase from a label."""

import pytest

from tests.api.test_mla_coverage_draft import APP, OFFICER, doc


@pytest.mark.spec("AT-56")
@pytest.mark.operation("mla_draft.purchase")
def test_mla_vehicle_purchase_same_car_and_changed_allocation(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "25000.00", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {
                    "use_of_proceeds": "purchase_motor_vehicle",
                    "amount": "25000.00",
                    "purpose_class": "personal_family_household",
                }
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    item = api.post(
        f"/credit-requests/{request}/collateral",
        {
            "collateral": {"collateral_type": "motor_vehicle", "state": "IA", "has_structure": "N"},
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert item.status_code == 200, item.text
    asset = item.json()["collateral_id"]
    link = item.json()["collateral_link_id"]
    overview = api.get(f"/applications/{APP}", OFFICER).json()
    line = next(r for r in overview["credit_requests"] if r["credit_request_id"] == request)["purposes"][0]
    allocation = line["purpose_allocation_id"]
    update = api.post(
        f"/entities/purpose_allocation/{allocation}/facts",
        {"values": {"property_improved_or_acquired": asset}, "source": "document"},
        OFFICER,
    )
    assert update.status_code == 200, update.text
    path = f"/applications/{APP}/credit-requests/{request}/mla/purchase"
    body = {
        "collateral_link_id": link,
        "collateral_id": asset,
        "purchase_date": "2027-02-28",
        "purchase_price": "30000.00",
        "cash_out": False,
        "purpose": "vehicle_purchase",
        "source_document_id": doc(api),
        "source_reference": "Fictional car purchase agreement",
    }
    other = api.post(
        f"/credit-requests/{request}/collateral",
        {
            "collateral": {"collateral_type": "motor_vehicle", "state": "IA", "has_structure": "N"},
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert other.status_code == 200, other.text
    assert (
        api.post(
            path,
            {
                **body,
                "collateral_link_id": other.json()["collateral_link_id"],
                "collateral_id": other.json()["collateral_id"],
            },
            OFFICER,
        ).status_code
        == 422
    )
    rejected_rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert (
        next(r for r in rejected_rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"]
        == "indeterminate"
    )
    assert api.post(path, {**body, "cash_out": True}, OFFICER).status_code == 422
    assert api.post(path, {**body, "purpose": "personal_property_purchase"}, OFFICER).status_code == 422
    assert api.post(path, {**body, "collateral_id": "other"}, OFFICER).status_code == 422
    assert api.post(path, body, "u-exam").status_code == 403
    response = api.post(path, body, OFFICER)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "not_covered"
    changed = api.post(
        f"/entities/purpose_allocation/{allocation}/facts",
        {"values": {"amount": "24000.00"}, "source": "document", "change_reason": "Corrected allocation"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
