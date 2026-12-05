"""The determination operations over HTTP, with no screen."""

import pytest

import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data

OFFICER = "u-officer"
UNDERWRITER = "u-uw1"
APPROVER = "u-appr1"
APP = "/applications/s01-app-1"


def run(api) -> dict:
    response = api.post(f"{APP}/determinations/run", {}, OFFICER)
    assert response.status_code == 200, response.text
    return response.json()


def by_rule(api) -> dict:
    items = api.get(f"{APP}/determinations", OFFICER).json()["items"]
    return {item["rule_id"]: item for item in items}


@pytest.mark.operation("determinations.run", "determinations.list")
def test_run_then_list_shows_the_rules_with_their_reasons(api):
    assert api.get(f"{APP}/determinations", OFFICER).json() == {"items": []}
    result = run(api)
    assert result["application_id"] == "s01-app-1"
    assert {change["rule_id"] for change in result["changes"]} >= {"AR-01", "AR-03"}
    rules = by_rule(api)
    assert {"AR-01", "AR-03"} <= set(rules)
    for rule_id in ("AR-01", "AR-03"):
        item = rules[rule_id]
        assert item["outcome"] and item["rationale"]
        assert item["effective_outcome"] == item["outcome"]
        assert item["override"] is None
    assert run(api)["changes"] == []


@pytest.mark.operation("determinations.run")
def test_run_for_an_unknown_application_is_404(api):
    response = api.post("/applications/none/determinations/run", {}, OFFICER)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("determinations.list")
def test_list_needs_a_user(api):
    response = api.get(f"{APP}/determinations")
    assert response.status_code == 401


@pytest.mark.operation("determinations.get")
def test_get_lists_a_fact_that_the_rule_read(api):
    run(api)
    item = by_rule(api)["AR-01"]
    detail = api.get(f"/determinations/{item['determination_id']}", OFFICER).json()
    assert detail["rule_id"] == "AR-01"
    assert detail["facts_read"]
    assert all(len(key.split(":")) == 3 for key in detail["facts_read"])
    assert "details" in detail and "params_read" in detail and "outcomes_read" in detail
    assert detail["overrides"] == []
    assert detail["earlier_versions"] == []


@pytest.mark.operation("determinations.get")
def test_get_unknown_determination_is_404(api):
    assert api.get("/determinations/99999", OFFICER).status_code == 404
    assert api.get("/determinations/abc", OFFICER).status_code == 404


@pytest.mark.operation("determinations.request_override", "determinations.approve_override", "determinations.get")
@pytest.mark.spec("F-3")
def test_override_needs_a_second_user(api):
    run(api)
    item = by_rule(api)["AR-01"]
    determination_id = item["determination_id"]
    invalid = api.post(
        f"/determinations/{determination_id}/override", {"outcome": "invalid", "reason": "test"}, OFFICER
    )
    assert invalid.status_code == 422
    asked = api.post(
        f"/determinations/{determination_id}/override",
        {"outcome": "consumer", "reason": "The file shows it."},
        "u-appr2",
    )
    assert asked.status_code == 200, asked.text
    override_id = asked.json()["override_id"]
    assert asked.json()["approved"] is False

    same = api.post(f"/overrides/{override_id}/approve", {}, "u-appr2")
    assert same.status_code == 403
    assert same.json()["error"]["code"] == "control"

    approved = api.post(f"/overrides/{override_id}/approve", {"authority": "credit policy 4"}, APPROVER)
    assert approved.status_code == 200, approved.text
    assert approved.json()["approved"] is True

    again = api.post(f"/overrides/{override_id}/approve", {}, APPROVER)
    assert again.status_code == 403
    assert again.json()["error"]["code"] == "control"

    shown = by_rule(api)["AR-01"]
    assert shown["outcome"] == item["outcome"]
    assert shown["effective_outcome"] == "consumer"
    assert shown["override"]["approved_by"] == APPROVER
    detail = api.get(f"/determinations/{determination_id}", OFFICER).json()
    assert detail["overrides"][0]["authority"] == "credit policy 4"


@pytest.mark.operation("determinations.request_override")
def test_override_refusals(api):
    run(api)
    determination_id = by_rule(api)["AR-01"]["determination_id"]
    path = f"/determinations/{determination_id}/override"
    empty = api.post(path, {"outcome": "other", "reason": ""}, OFFICER)
    assert empty.status_code == 403
    assert empty.json()["error"]["code"] == "control"
    missing = api.post(path, {"outcome": "other"}, OFFICER)
    assert missing.status_code == 400
    assert api.post("/determinations/99999/override", {"outcome": "x", "reason": "y"}, OFFICER).status_code == 404


@pytest.mark.operation("determinations.approve_override")
def test_approve_unknown_override_is_404(api):
    assert api.post("/overrides/99999/approve", {}, APPROVER).status_code == 404
