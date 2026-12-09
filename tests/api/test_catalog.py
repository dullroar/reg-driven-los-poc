"""The catalog operations over HTTP, with no screen."""

import pytest

pytestmark = pytest.mark.operation("catalog.entities", "catalog.entity", "catalog.code_set")


def test_entities_list_parents_children_and_restricted(api):
    items = {item["entity"]: item for item in api.get("/catalog/entities", "u-officer").json()["items"]}
    assert "address" in items["party"]["children"]
    assert items["address"]["parents"] == ["party_id"]
    assert items["monitoring_information"]["restricted"] is True
    assert items["party"]["restricted"] is False


def test_entities_needs_a_user(api):
    response = api.get("/catalog/entities")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "no_user"


def test_entity_gives_the_form_data(api):
    data = api.get("/catalog/entities/party", "u-officer").json()
    by_name = {item["attribute"]: item for item in data["attributes"]}
    birth = by_name["date_of_birth"]
    assert birth["type"] == "Date"
    assert birth["obligation_class"] == "M"
    assert "095" in birth["spec_ids"]
    assert by_name["party_kind"]["code_set"] and by_name["party_kind"]["codes"]


def test_entity_gives_the_form_group_of_each_attribute(api):
    data = api.get("/catalog/entities/credit_request", "u-officer").json()
    groups = {item["attribute"]: item["group"] for item in data["attributes"]}
    assert groups["requested_amount"] == "first"
    assert groups["note_amount"] == "later"
    assert groups["credit_request_id"] == "system"
    other = api.get("/catalog/entities/address", "u-officer").json()
    assert {item["group"] for item in other["attributes"]} == {"later"}


def test_tri_attribute_has_no_code_set(api):
    data = api.get("/catalog/entities/party", "u-officer").json()
    closely = next(item for item in data["attributes"] if item["attribute"] == "closely_held")
    assert closely["type"] == "Tri"
    assert closely["code_set"] is None
    assert closely["codes"] == []


def test_entity_restricted_is_shown(api):
    data = api.get("/catalog/entities/monitoring_information", "u-comp").json()
    assert data["restricted"] is True


def test_entity_unknown_is_404(api):
    response = api.get("/catalog/entities/nothing", "u-officer")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_code_set_lists_codes(api):
    data = api.get("/catalog/entities/party", "u-officer").json()
    name = next(item["code_set"] for item in data["attributes"] if item["attribute"] == "party_kind")
    result = api.get(f"/catalog/code-sets/{name}", "u-officer").json()
    assert {item["code"] for item in result["items"]} >= {"individual", "legal_entity"}


def test_code_set_unknown_is_404(api):
    response = api.get("/catalog/code-sets/nothing", "u-officer")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
