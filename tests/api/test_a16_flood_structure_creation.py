"""A single building intake must create only the final physical building obligation."""

import pytest

from tests.api.test_a14_flood_duty_recurrence import APP, USER, _child, _rows


@pytest.mark.operation("applications.add_child", "deadlines.list", "events.list")
@pytest.mark.spec("DL-26", "AT-36")
@pytest.mark.parametrize(
    ("values", "keys"),
    [
        ({"structure_kind": "building", "physical_building_id": "BUILDING-A", "residential_units": 1}, ["BUILDING-A"]),
        ({"physical_building_id": "BUILDING-A", "residential_units": 1, "structure_kind": "building"}, ["BUILDING-A"]),
        ({"physical_building_id": "NOT-A-BUILDING", "structure_kind": "other"}, []),
    ],
)
def test_initial_structure_facts_emit_only_the_final_building_scope(api, values, keys):
    _child(api, "structure", **values)
    history = api.get(f"{APP}/events", USER)
    assert history.status_code == 200, history.text
    opened = [
        event
        for event in history.json()["items"]
        if event["event_type"] == "flood_duty_opened" and event["payload"]["deadline_rule_id"] == "DL-26"
    ]
    assert [event["payload"]["physical_building_id"] for event in opened] == keys
    ids = {event["event_id"] for event in opened}
    # Keep any application-wide placeholder separate from these exact building occurrences.
    typed = [row for row in _rows(api).values() if row["trigger_event_id"] in ids]
    assert [row["status"] for row in typed] == ["open"] * len(keys)
