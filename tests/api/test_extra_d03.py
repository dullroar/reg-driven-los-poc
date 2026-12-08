"""The extra operation of the application screens: the valuations of a collateral, over HTTP."""

import pytest

import los.services.valuation  # noqa: F401 - registers the loader of the event types before the fixture loads the data

OFFICER = "u-officer"


@pytest.mark.operation("valuations.list", "valuations.order")
def test_list_valuations_after_order(api):
    assert api.get("/collateral/s01-col-1/valuation-list", OFFICER).json() == {"items": []}
    ordered = api.post("/collateral/s01-col-1/valuations", {"evaluator_party_id": "inst-party-appraiser"}, OFFICER)
    assert ordered.status_code == 200, ordered.text
    items = api.get("/collateral/s01-col-1/valuation-list", OFFICER).json()["items"]
    assert [item["valuation_id"] for item in items] == [ordered.json()["valuation_id"]]
    assert items[0]["evaluator_party_id"] == "inst-party-appraiser"


@pytest.mark.operation("valuations.list")
def test_list_valuations_of_unknown_collateral_is_404(api):
    response = api.get("/collateral/nothing/valuation-list", OFFICER)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
