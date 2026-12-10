"""Purpose analysis must be recorded by the authenticated analyst."""

import json

import pytest


@pytest.mark.operation("facts.record")
@pytest.mark.spec("AR-01", "F-1")
def test_purpose_generic_fact_writer_cannot_spoof_an_analyst(api):
    body = {
        "values": {
            "primary_purpose_analysis": json.dumps(
                {"conclusion": "consumer", "reasons": "Reviewed the allocation", "analyst_user_id": "u-uw1"}
            )
        },
        "source": "staff_observed",
        "change_reason": "Review",
    }
    response = api.post("/entities/credit_request/s01-cr-1/facts", body, "u-officer")
    assert response.status_code == 422, response.text
    assert "purpose" in response.json()["error"]["message"].lower()


@pytest.mark.operation("purpose_analysis.record", "facts.record", "tasks.list", "tasks.close", "worklists.mine")
@pytest.mark.spec("AR-01", "F-4")
def test_purpose_allocation_change_needs_actor_bound_confirmation(api):
    path = "/credit-requests/s01-cr-1/purpose-analysis"
    analysis = {"conclusion": "consumer", "reasons": "The proceeds buy the residence."}
    assert api.post(path, analysis, "u-comp").status_code == 403
    first = api.post(path, analysis, "u-officer")
    assert first.status_code == 200, first.text
    assert first.json()["changed"] is True
    before_events = api.get("/applications/s01-app-1/events", "u-officer").json()["items"]
    facts_path = "/entities/purpose_allocation/s01-pa-1/facts"
    same = {"values": {"amount": "250000.00"}, "source": "staff_observed", "change_reason": "Review"}
    assert api.post(facts_path, same, "u-officer").status_code == 200
    assert api.get("/applications/s01-app-1/events", "u-officer").json()["items"] == before_events
    assert api.post(path, {"confirm_previous": True}, "u-uw1").json()["changed"] is False
    changed = {**same, "values": {"amount": "240000.00"}}
    assert api.post(facts_path, changed, "u-officer").status_code == 200
    tasks = api.get("/applications/s01-app-1/tasks", "u-uw1").json()["items"]
    task = next(item for item in tasks if item["kind"] == "review_purpose_analysis")
    assert task["ref"] == "AR-01:s01-cr-1" and "amount" in task["title"]
    rules = api.get("/applications/s01-app-1/determinations", "u-officer").json()["items"]
    ar01 = next(item for item in rules if item["rule_id"] == "AR-01" and item["subject_id"] == "s01-cr-1")
    assert ar01["outcome"] == "indeterminate"
    bypass = api.post(
        f"/determinations/{ar01['determination_id']}/override",
        {"outcome": "consumer", "reason": "Skip review"},
        "u-officer",
    )
    assert bypass.status_code == 403
    assert api.post(f"/tasks/{task['task_id']}/close", {}, "u-uw1").status_code != 200
    lists = api.get("/worklists/mine", "u-uw1").json()["sections"]
    analyst = next(section for section in lists if section["section_id"] == "analyst")
    assert any(any(item["task_id"] == task["task_id"] for item in row["purpose_reviews"]) for row in analyst["rows"])
    confirmed = api.post(path, {"confirm_previous": True}, "u-uw1")
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["fact_id"] != first.json()["fact_id"]
    current = api.get("/entities/credit_request/s01-cr-1/facts", "u-uw1").json()["facts"]["primary_purpose_analysis"]
    assert current["value"]["analyst_user_id"] == "u-uw1" and current["collected_by"] == "u-uw1"
    assert current["value"]["affirmed_fact_id"] == first.json()["fact_id"]
    assert current["value"]["allocation_versions"]["s01-pa-1"]["amount"]
    history = api.get("/entities/credit_request/s01-cr-1/facts/primary_purpose_analysis/history", "u-uw1").json()[
        "items"
    ]
    assert len(history) == 2
    tasks = api.get("/applications/s01-app-1/tasks", "u-uw1", status="all").json()["items"]
    assert next(item for item in tasks if item["task_id"] == task["task_id"])["status"] == "done"


@pytest.mark.operation("purpose_analysis.record")
def test_purpose_confirmation_requires_an_existing_analysis(api):
    path = "/credit-requests/s01-cr-1/purpose-analysis"
    assert api.post(path, {"confirm_previous": True}, "u-officer").status_code == 422
    assert (
        api.post(
            "/credit-requests/no-such-request/purpose-analysis", {"confirm_previous": True}, "u-officer"
        ).status_code
        == 404
    )


@pytest.mark.operation("purpose_analysis.record")
def test_purpose_confirmation_refuses_malformed_legacy_and_incomplete_allocations(api):
    from los.operations import open_session
    from los.services.facts import create_row

    path = "/credit-requests/s01-cr-1/purpose-analysis"
    with open_session(api.db) as rt:
        rt.store.set(
            "credit_request",
            "s01-cr-1",
            "primary_purpose_analysis",
            {"conclusion": ["consumer"], "reasons": "old", "analyst_user_id": "old"},
            source="staff_observed",
            collected_by="test",
        )
    assert api.post(path, {"confirm_previous": True}, "u-officer").status_code == 422
    with open_session(api.db) as rt:
        create_row(rt, "purpose_allocation", by="test", parents={"credit_request_id": "s01-cr-1"})
    response = api.post(path, {"conclusion": "consumer", "reasons": "Review"}, "u-officer")
    assert response.status_code == 422 and "amount and purpose class" in response.text
