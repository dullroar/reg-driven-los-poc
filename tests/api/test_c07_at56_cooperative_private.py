"""A scoped documented cooperative interest secures a dwelling for MLA."""

import pytest

from tests.api.test_mla_coverage_draft import APP, OFFICER, doc


@pytest.mark.spec("AT-56")
@pytest.mark.parametrize("attached", ["N", "Y"])
def test_mla_cooperative_exact_documented_lien_does_not_depend_on_real_property_attachment(api, attached):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "25000.00", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {"use_of_proceeds": "other", "amount": "25000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    item = api.post(
        f"/credit-requests/{request}/collateral",
        {
            "collateral": {
                "collateral_type": "other",
                "state": "IA",
                "has_structure": "Y",
                "cooperative_unit": True,
                "attached_to_real_property": attached,
            },
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert item.status_code == 200, item.text
    link, collateral = item.json()["collateral_link_id"], item.json()["collateral_id"]
    body = {
        "kind": "property",
        "document_id": doc(api),
        "as_of_date": "2027-02-28",
        "evidence": {
            "source": "Fictional documented cooperative unit and lien",
            "all_security_documented": True,
            "liens": [
                {
                    "collateral_link_id": link,
                    "collateral_id": collateral,
                    "mode": "present",
                    "structure_type": "individual_cooperative",
                    "individual_occupancy_interest": True,
                }
            ],
        },
    }
    response = api.post(f"/applications/{APP}/credit-requests/{request}/respa-evidence", body, OFFICER)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    ar21 = next(row for row in rows if row["rule_id"] == "AR-21" and row["subject_id"] == request)
    assert ar21["outcome"] == "not_covered"
    detail = api.get(f"/determinations/{ar21['determination_id']}", OFFICER).json()
    assert detail["details"]["basis"] == "cooperative_dwelling_lien"
    assert detail["details"]["collateral_link_id"] == link
    changed = api.post(
        f"/entities/collateral_link/{link}/facts",
        {"values": {"lien_position": "0"}, "source": "document", "change_reason": "The interest is no longer secured"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    ar21 = next(row for row in rows if row["rule_id"] == "AR-21" and row["subject_id"] == request)
    assert ar21["outcome"] == "indeterminate"
