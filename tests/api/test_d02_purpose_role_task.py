"""A real stale purpose analysis can be sent to the authorized loan officer."""

import pytest


@pytest.mark.operation("tasks.request_purpose_review")
def test_task_request_purpose_review_is_scoped_to_live_evidence(api):
    app, req = "s01-app-1", "s01-cr-1"
    assert (
        api.post(
            f"/credit-requests/{req}/purpose-analysis",
            {"conclusion": "consumer", "reasons": "The proceeds buy the residence."},
            "u-officer",
        ).status_code
        == 200
    )
    assert (
        api.post(
            "/entities/purpose_allocation/s01-pa-1/facts",
            {"values": {"amount": "240000.00"}, "source": "staff_observed", "change_reason": "Revised amount"},
            "u-officer",
        ).status_code
        == 200
    )
    tasks = api.get(f"/applications/{app}/tasks", "u-uw1").json()["items"]
    original = next(item for item in tasks if item["kind"] == "review_purpose_analysis")
    path = f"/applications/{app}/tasks/{original['task_id']}/request-purpose-review"
    result = api.post(path, {}, "u-uw1")
    assert result.status_code == 200, result.text
    assigned = result.json()["task_id"]
    assert api.post(path, {}, "u-uw1").json()["task_id"] == assigned
    assert api.post(path.replace(app, "missing"), {}, "u-uw1").status_code == 404
    assert api.post(path, {}, "u-exam").status_code == 403
    sections = api.get("/worklists/mine", "u-officer").json()["sections"]
    assert any(
        row.get("task_id") == assigned and row.get("requested_by") == "u-uw1"
        for section in sections
        for row in section["rows"]
    )
    assert api.post(f"/tasks/{assigned}/close", {}, "u-officer").status_code == 200
    assert any(
        item["task_id"] == original["task_id"]
        for item in api.get(f"/applications/{app}/tasks", "u-uw1").json()["items"]
    )
    assert (
        api.post(f"/credit-requests/{req}/purpose-analysis", {"confirm_previous": True}, "u-officer").status_code == 200
    )
    assert api.post(path, {}, "u-uw1").status_code == 422
