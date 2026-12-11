"""Role requests use a live, application-scoped stop and authenticated actor."""

import pytest

from tests.api.test_decisions import APP, set_status
from tests.organization_support import assign_office_api


@pytest.mark.operation("tasks.request_role")
def test_task_request_office_role_is_scoped_idempotent_and_not_a_gate_clearance(api, db_path):
    set_status(db_path, "underwriting")
    path = f"/applications/{APP}/tasks/request-role"
    body = {"gate_id": "G-03", "blocker_code": "G03_ORGANIZATION_MISSING"}
    before = api.get(f"/applications/{APP}/gates/G-03", "u-uw1", decision="approve").json()
    assert any(b["code"] == body["blocker_code"] for b in before["blockers"])
    first = api.post(path, body, "u-uw1")
    assert first.status_code == 200, first.text
    task = first.json()["task_id"]
    assert api.post(path, body, "u-uw1").json()["task_id"] == task
    other = api.post(path, body, "u-officer")
    assert other.status_code == 200, other.text
    assert other.json()["task_id"] != task
    assert api.post(path, body, "u-exam").status_code == 403
    assert api.post(path.replace(APP, "missing"), body, "u-uw1").status_code == 404
    assert api.post(path, {**body, "blocker_code": "unknown"}, "u-uw1").status_code == 422
    work = api.get("/worklists/mine", "u-officer").json()
    assert any(
        row.get("task_id") == task
        and row.get("requested_by") == "u-uw1"
        and row.get("requester_name") == "Ulysses Underhill"
        for section in work["sections"]
        for row in section["rows"]
    )
    assert not any(
        row.get("task_id") == task
        for section in api.get("/worklists/mine", "u-comp").json()["sections"]
        for row in section["rows"]
    )
    assert any(
        b["code"] == body["blocker_code"]
        for b in api.get(f"/applications/{APP}/gates/G-03", "u-uw1", decision="approve").json()["blockers"]
    )
    assert api.post(f"/tasks/{task}/close", {}, "u-comp").status_code == 403
    assert api.post(f"/tasks/{task}/close", {}, "u-officer").status_code == 200
    assert any(
        item["task_id"] == other.json()["task_id"]
        for item in api.get(f"/applications/{APP}/tasks", "u-officer").json()["items"]
    )
    assert any(
        b["code"] == body["blocker_code"]
        for b in api.get(f"/applications/{APP}/gates/G-03", "u-uw1", decision="approve").json()["blockers"]
    )
    assign_office_api(api, APP)
    assert api.post(path, body, "u-uw1").status_code == 422
