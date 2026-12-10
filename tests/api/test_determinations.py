"""The determination operations over HTTP, with no screen."""

import sqlite3
from contextlib import closing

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


def _open_resolve_task(api, ref: str) -> None:
    """Put the task of an undecided rule in the database. The seed data leaves no rule undecided."""
    with closing(sqlite3.connect(api.db)) as conn, conn:
        conn.execute(
            "INSERT INTO task (application_id, kind, title, spec_id, ref, status, created_at)"
            " VALUES ('s01-app-1', 'resolve_determination', 'Resolve the rule.', 'DT-1', ?, 'open',"
            " '2027-01-04T09:00:00-07:00')",
            (ref,),
        )


@pytest.mark.operation("determinations.approve_override")
@pytest.mark.spec("F-3", "DT-1")
@pytest.mark.parametrize(("outcome", "status"), [("consumer", "done"), ("indeterminate", "open")])
def test_an_approved_override_closes_the_task_of_the_rule(api, outcome, status):
    run(api)
    item = by_rule(api)["AR-01"]
    ref = f"AR-01:{item['subject_id']}"
    _open_resolve_task(api, ref)

    def task() -> dict:
        items = api.get(f"{APP}/tasks", OFFICER, status="all").json()["items"]
        (found,) = [t for t in items if t["ref"] == ref]
        return found

    asked = api.post(
        f"/determinations/{item['determination_id']}/override",
        {"outcome": outcome, "reason": "The file shows it."},
        "u-appr2",
    )
    assert asked.status_code == 200, asked.text
    assert task()["status"] == "open"  # A request alone closes nothing.

    approved = api.post(f"/overrides/{asked.json()['override_id']}/approve", {}, APPROVER)
    assert approved.status_code == 200, approved.text
    found = task()
    assert found["status"] == status
    closed = f"Resolve the rule. Closed: an override of AR-01 to {outcome} was approved."
    assert found["title"] == (closed if status == "done" else "Resolve the rule.")


@pytest.mark.operation("determinations.approve_override")
@pytest.mark.spec("F-3", "AR-16", "164")
def test_flood_escrow_unknown_is_not_erased_by_an_approved_override(api):
    children = "/entities/collateral/s01-col-1/children"
    structure = api.post(
        f"{children}/structure",
        {
            "values": {"structure_kind": "building", "residential_units": "1", "residential_use": "Y"},
            "source": "document",
        },
        OFFICER,
    )
    assert structure.status_code == 200, structure.text
    form = api.post(
        f"{children}/flood_determination",
        {
            "values": {"structure_id": structure.json()["entity_id"], "in_sfha": "Y", "community_participates": "Y"},
            "source": "document",
        },
        OFFICER,
    )
    assert form.status_code == 200, form.text
    # Insurable value is still missing, so the federal rule is not decided.
    original = by_rule(api)["AR-16"]
    assert original["outcome"] == "indeterminate"
    path = f"/entities/flood_determination/{form.json()['entity_id']}/facts"
    before = api.get(path, OFFICER).json()["facts"]["escrow_required"]
    assert before["value"] == "Unknown"
    request = api.post(
        f"/determinations/{original['determination_id']}/override",
        {"outcome": "exempt", "reason": "Credit approval does not establish the federal assessment."},
        "u-appr2",
    )
    assert request.status_code == 200, request.text
    approved = api.post(f"/overrides/{request.json()['override_id']}/approve", {}, APPROVER)
    assert approved.status_code == 200, approved.text
    effective = by_rule(api)["AR-16"]
    assert effective["outcome"] == "indeterminate" and effective["effective_outcome"] == "exempt"
    assert effective["determination_id"] == original["determination_id"]
    assert api.get(path, OFFICER).json()["facts"]["escrow_required"] == before
    tasks = api.get(f"{APP}/tasks", OFFICER, status="all").json()["items"]
    assert any(t["ref"] == f"AR-16:{effective['subject_id']}" and t["status"] == "open" for t in tasks)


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


@pytest.mark.operation("determinations.refuse_override", "determinations.get")
@pytest.mark.spec("F-3", "IC-2")
def test_override_refusal_preserves_earlier_approval_and_open_rule_task(api):
    run(api)
    original = by_rule(api)["AR-03"]
    determination_id = original["determination_id"]
    path = f"/determinations/{determination_id}/override"
    first = api.post(path, {"outcome": "covered", "reason": "Original request"}, OFFICER).json()["override_id"]
    assert api.post(f"/overrides/{first}/approve", {}, APPROVER).status_code == 200
    second = api.post(path, {"outcome": "indeterminate", "reason": "New request"}, OFFICER).json()["override_id"]
    with closing(sqlite3.connect(api.db)) as conn, conn:
        conn.execute(
            "UPDATE determination_override SET requested_at = '2027-01-01T00:00:00+00:00' WHERE override_id = ?",
            (second,),
        )
    pending = api.get(f"{APP}/regimes", OFFICER).json()["regimes"]
    assert any("override of AR-03 waits" in reason["text"] for regime in pending for reason in regime["reasons"])
    ref = f"AR-03:{original['subject_id']}"
    _open_resolve_task(api, ref)
    assert api.post(f"/overrides/{second}/refuse", {"reason": "No authority"}, OFFICER).status_code == 403
    assert api.post(f"/overrides/{second}/refuse", {"reason": " "}, APPROVER).status_code == 403
    refused = api.post(f"/overrides/{second}/refuse", {"reason": "Evidence is insufficient"}, APPROVER)
    assert refused.status_code == 200, refused.text
    assert refused.json()["status"] == "refused"
    assert api.post(f"/overrides/{second}/approve", {}, APPROVER).status_code == 403
    assert api.post(f"/overrides/{second}/refuse", {"reason": "Again"}, APPROVER).status_code == 403
    detail = api.get(f"/determinations/{determination_id}", "u-exam").json()
    assert detail["effective_outcome"] == "covered"
    assert [row["status"] for row in detail["overrides"]] == ["approved", "refused"]
    assert detail["overrides"][1]["refusal_reason"] == "Evidence is insufficient"
    assert detail["overrides"][1]["refused_by"] == APPROVER
    assert detail["overrides"][1]["refused_at"] and detail["overrides"][1]["requested_at"]
    regimes = api.get(f"{APP}/regimes", OFFICER).json()["regimes"]
    assert not any("override of AR-03 waits" in reason["text"] for regime in regimes for reason in regime["reasons"])
    compliance = api.get(f"{APP}/compliance-file", "u-exam").json()
    trail = [item for regime in compliance["regimes"] for item in regime["overrides"] if item["override_id"] == second]
    assert trail and all(item["refusal_reason"] == "Evidence is insufficient" for item in trail)
    period = {"period_start": "2027-03-01", "period_end": "2027-03-31"}
    report = api.get("/reports/overrides-and-exceptions", OFFICER, **period).json()["items"]
    entry = next(item for item in report if item["details"].get("override_id") == second)
    assert entry["details"]["status"] == "refused" and entry["details"]["refusal_reason"] == "Evidence is insufficient"
    tasks = api.get(f"{APP}/tasks", OFFICER, status="all").json()["items"]
    assert next(item for item in tasks if item["ref"] == ref)["status"] == "open"


@pytest.mark.operation("determinations.refuse_override")
def test_refuse_unknown_override_is_404(api):
    assert api.post("/overrides/99999/refuse", {"reason": "Review"}, APPROVER).status_code == 404
    assert api.post("/overrides/9223372036854775807/refuse", {"reason": "Review"}, APPROVER).status_code == 404
    assert api.post("/overrides/9223372036854775808/refuse", {"reason": "Review"}, APPROVER).status_code == 404
