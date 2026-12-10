"""The deadline screen lets staff attach the form to the exact current building duty."""

import pytest

from los.operations import all_operations
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

APP = "/applications/s01-app-1"
ACTION = f"{APP}/flood-determination-completions"
OFFICER = "u-officer"


@pytest.fixture(scope="module", autouse=True)
def operation_reference_loaders():
    all_operations()


def _post(client, path, body):
    response = client.post(f"/api/v1{path}", json=body, headers={"X-LOS-User": OFFICER})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.spec("DL-26", "AT-36")
def test_recur_screen_offers_an_act_only_for_the_linked_current_form(client):
    building = _post(
        client,
        "/entities/collateral/s01-col-1/children/structure",
        {"values": {"physical_building_id": "BUILDING-1", "residential_units": 1}, "source": "document"},
    )["entity_id"]
    _post(client, f"{APP}/determinations/run", {})
    sign_in(client, OFFICER)
    no_form = client.get(APP)
    assert no_form.status_code == 200 and f'action="{ACTION}"' not in no_form.text
    events = client.get(f"{APP}/events")
    assert events.status_code == 200
    event_text = visible_text(events.text)
    assert "Flood duty opened\nThe system" in event_text
    assert "Flood duties assessed\nThe system" in event_text
    assert "Not found" not in event_text

    document = _post(
        client, "/documents", {"document_type": "flood_determination_form", "source": "Demonstration flood provider"}
    )["document_id"]
    form = _post(
        client,
        "/entities/collateral/s01-col-1/children/flood_determination",
        {"values": {"structure_id": building, "sfhdf_document_id": document, "in_sfha": "N"}, "source": "document"},
    )["entity_id"]
    _post(client, f"{APP}/determinations/run", {})
    page = client.get(APP)
    assert page.status_code == 200 and screen_problems(page.text) == []
    assert "Record the flood determination" in visible_text(page.text)
    assert f'action="{ACTION}"' in page.text
    row = client.get(f"/api/v1{APP}/deadlines", headers={"X-LOS-User": OFFICER})
    (current,) = [r for r in row.json()["legal"] if r["deadline_rule_id"] == "DL-26" and r["status"] == "open"]
    sign_in(client, "u-exam")
    assert f'action="{ACTION}"' not in client.get(APP).text
    sign_in(client, OFFICER)
    assert client.post(ACTION, data={"flood_form": f"{current['deadline_id']}/{form}/{document}"}).status_code == 303
    after = client.get(f"/api/v1{APP}/deadlines", headers={"X-LOS-User": OFFICER})
    (proved,) = [r for r in after.json()["legal"] if r["deadline_id"] == current["deadline_id"]]
    assert proved["status"] == "met" and proved["satisfied_by_event_id"]
    assert f'action="{ACTION}"' not in client.get(APP).text
