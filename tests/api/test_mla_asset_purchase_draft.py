"""A scoped documentary purchase attestation does not infer a purchase from a label."""

import pytest

from tests.api.test_mla_coverage_draft import APP, OFFICER, doc


@pytest.mark.operation("mla_draft.purchase")
def test_mla_asset_purchase_actual_links_and_changed_allocation(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "25000.00", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {
                    "use_of_proceeds": "machinery_equipment",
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
            "collateral": {"collateral_type": "equipment", "state": "IA", "has_structure": "N"},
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
        "purpose": "personal_property_purchase",
        "source_document_id": doc(api),
        "source_reference": "Fictional tractor purchase agreement",
    }
    assert api.post(path, {**body, "collateral_id": "other"}, OFFICER).status_code == 422
    assert api.post(path, body, "u-exam").status_code == 403
    response = api.post(path, body, OFFICER)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "not_covered"
    charge = api.post(
        f"/applications/{APP}/fees",
        {"credit_request_id": request, "fee_type": "credit_report", "amount": "100.00"},
        OFFICER,
    )
    assert charge.status_code == 200, charge.text
    evidence = {
        "terms": {
            "amount": "25000.00",
            "rate": "12.000",
            "maturity_date": "2027-04-01",
            "first_payment_date": "2027-04-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "25250.00",
        },
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [
            {
                "fee_id": charge.json()["fee_id"],
                "kind": "credit_insurance",
                "source_document_id": doc(api),
                "timing": "prepaid_from_proceeds",
            }
        ],
        "document_id": doc(api),
        "source_reference": "Fictional financed credit insurance",
    }
    omitted = {key: value for key, value in evidence.items() if key != "fee_inventory"}
    response = api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", omitted, OFFICER)
    assert response.status_code == 400
    evidence["fee_inventory"][0]["kind"] = "finance_charge"
    response = api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", evidence, OFFICER)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "not_covered"
    evidence["fee_inventory"][0]["kind"] = "credit_insurance"
    response = api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", evidence, OFFICER)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
    for gate in ("G-03", "G-05"):
        blockers = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()["blockers"]
        assert any(item["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for item in blockers)
    insurance_id = response.json()["event_id"]
    evidence["fee_inventory"][0]["kind"] = "finance_charge"
    replaced = api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", evidence, OFFICER)
    assert replaced.status_code == 200 and replaced.json()["event_id"] != insurance_id
    retry = api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", evidence, OFFICER)
    assert retry.json()["event_id"] == replaced.json()["event_id"]
    for gate in ("G-03", "G-05"):
        blockers = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()["blockers"]
        assert not any(item["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for item in blockers)
    evidence["fee_inventory"][0]["kind"] = "credit_insurance"
    assert (
        api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", evidence, OFFICER).status_code
        == 200
    )
    zero = api.post(
        f"/entities/fee/{charge.json()['fee_id']}/facts",
        {"values": {"amount": "0.00"}, "source": "document", "change_reason": "Corrected charge"},
        OFFICER,
    )
    assert zero.status_code == 200
    for gate in ("G-03", "G-05"):
        blockers = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()["blockers"]
        assert any(item["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for item in blockers)
    assert (
        api.post(f"/applications/{APP}/credit-requests/{request}/mla/mapr-evidence", evidence, OFFICER).status_code
        == 200
    )
    for gate in ("G-03", "G-05"):
        blockers = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()["blockers"]
        assert not any(item["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for item in blockers)
    updated = api.post(
        f"/entities/fee/{charge.json()['fee_id']}/facts",
        {"values": {"amount": "110.00"}, "source": "document", "change_reason": "Corrected charge"},
        OFFICER,
    )
    assert updated.status_code == 200, updated.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
    for gate in ("G-03", "G-05"):
        blockers = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()["blockers"]
        assert any(item["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for item in blockers)
    changed = api.post(
        f"/entities/purpose_allocation/{allocation}/facts",
        {"values": {"amount": "24000.00"}, "source": "document", "change_reason": "Corrected allocation"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
