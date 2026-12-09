"""Record flood escrow evidence over the headless fact operations."""

import json

import pytest

USER = "u-officer"


@pytest.mark.operation("applications.add_child", "facts.record", "facts.history")
@pytest.mark.spec("AR-16")
def test_flood_escrow_evidence_is_versioned_through_the_api(api):
    made = api.post(
        "/entities/collateral/s01-col-1/children/insurance_policy",
        {
            "values": {"flood_escrow_association_provider": "Y", "flood_escrow_common_expense": "Y"},
            "source": "document",
            "verification_status": "documented",
        },
        USER,
    )
    assert made.status_code == 200, made.text
    policy = made.json()["entity_id"]
    path = f"/entities/insurance_policy/{policy}/facts"
    changed = api.post(
        path,
        {"values": {"flood_escrow_common_expense": "Unknown"}, "source": "document", "change_reason": "new evidence"},
        USER,
    )
    assert changed.status_code == 200, changed.text
    history = api.get(f"{path}/flood_escrow_common_expense/history", USER)
    assert [item["value"] for item in history.json()["items"]] == ["Y", "Unknown"]
    request = "/entities/credit_request/s01-cr-1/facts"
    payment = {"days_past_due": 91, "prior_nonperforming": False, "permanently_modified": False, "fully_cured": False}
    written = api.post(
        request,
        {
            "values": {
                "flood_escrow_payment_status": json.dumps(payment),
                "flood_escrow_transaction_date": "2027-03-01",
            },
            "source": "document",
        },
        USER,
    )
    assert written.status_code == 200, written.text
    bad = api.post(
        request,
        {
            "values": {"flood_escrow_payment_status": '{"days_past_due":-1}'},
            "source": "document",
            "change_reason": "correction",
        },
        USER,
    )
    assert bad.status_code == 422, bad.text
