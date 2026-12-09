"""Flood input facts through the normal headless entity operations."""

import json

import pytest

from los.db.connection import connect

USER = "u-officer"
COLLATERAL = "s01-col-1"


@pytest.mark.operation("applications.add_child", "facts.record", "facts.history")
@pytest.mark.spec("AR-16")
def test_flood_facts_use_existing_child_and_fact_operations(api, db_path):
    def child(kind, values):
        return api.post(
            f"/entities/collateral/{COLLATERAL}/children/{kind}",
            {"values": values, "source": "document", "verification_status": "documented"},
            USER,
        )

    building = child("structure", {"residential_units": 1, "physical_building_id": "BLD-1"})
    assert building.status_code == 200, building.text
    building_id = building.json()["entity_id"]
    invalid = child("flood_determination", {"structure_id": "not-a-structure"})
    assert invalid.status_code == 422, invalid.text
    conn = connect(db_path)
    try:
        assert (
            conn.execute("SELECT COUNT(*) FROM flood_determination WHERE collateral_id = ?", (COLLATERAL,)).fetchone()[
                0
            ]
            == 0
        )
    finally:
        conn.close()
    form = child("flood_determination", {"structure_id": building_id})
    assert form.status_code == 200, form.text
    policy = child(
        "insurance_policy", {"building_allocations": json.dumps({"BLD-1": "100000.00", "other": "50000.00"})}
    )
    assert policy.status_code == 200, policy.text
    path = f"/entities/insurance_policy/{policy.json()['entity_id']}/facts"
    bad = api.post(
        path,
        {"values": {"building_allocations": '{"BLD-1":"-1.00"}'}, "source": "document", "change_reason": "correction"},
        USER,
    )
    assert bad.status_code == 422, bad.text
    history = api.get(f"{path}/building_allocations/history", USER)
    assert history.status_code == 200, history.text
    assert len(history.json()["items"]) == 1
    principal = api.post(
        "/entities/credit_request/s01-cr-1/facts",
        {"values": {"outstanding_principal_balance": "1e999"}, "source": "document"},
        USER,
    )
    assert principal.status_code == 422, principal.text


@pytest.mark.operation("applications.add_child", "facts.record", "facts.history")
@pytest.mark.spec("AR-16")
def test_detached_personal_use_tri_is_editable_and_keeps_history(api):
    created = api.post(
        f"/entities/collateral/{COLLATERAL}/children/structure",
        {"values": {"flood_detached_personal_use": "Y"}, "source": "document"},
        USER,
    )
    assert created.status_code == 200, created.text
    path = f"/entities/structure/{created.json()['entity_id']}/facts"
    for value in ("N", "Unknown"):
        response = api.post(
            path,
            {
                "values": {"flood_detached_personal_use": value},
                "source": "document",
                "change_reason": "updated evidence",
            },
            USER,
        )
        assert response.status_code == 200, response.text
    bad = api.post(
        path,
        {"values": {"flood_detached_personal_use": "maybe"}, "source": "document", "change_reason": "updated evidence"},
        USER,
    )
    assert bad.status_code == 422, bad.text
    history = api.get(f"{path}/flood_detached_personal_use/history", USER)
    assert [item["value"] for item in history.json()["items"]] == ["Y", "N", "Unknown"]
