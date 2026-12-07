"""The deadline, event and task operations over HTTP, with no screen."""

import pytest

import los.deadlines.notice_clocks as notice_clocks
import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data
from los.operations import open_session
from los.workflow.events import record_event
from los.workflow.tasks import open_task

OFFICER = "u-officer"
APP = "/applications/s01-app-1"


def prepare(api) -> None:
    """Run the rules, then record the sixth TRID element (EV-03), which starts DL-01. Add the class O rows."""
    assert api.post(f"{APP}/determinations/run", {}, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        record_event(rt, "s01-app-1", "EV-03", by=OFFICER)
        notice_clocks.warnings(rt, "s01-app-1")


@pytest.mark.operation("deadlines.list")
@pytest.mark.spec("DL-R1")
def test_internal_warnings_are_apart_from_the_legal_deadlines(api):
    prepare(api)
    result = api.get(f"{APP}/deadlines", OFFICER).json()
    legal = {row["deadline_rule_id"]: row for row in result["legal"]}
    assert {row["class"] for row in result["legal"]} == {"M"}
    assert result["internal_warnings"]
    assert {row["class"] for row in result["internal_warnings"]} == {"O"}
    first = legal["DL-01"]
    assert first["due_at"] == "2027-03-04"
    assert first["status"] == "open"
    assert first["trigger_event"] == "EV-03"
    assert first["calendar"] == "BD-G"
    assert first["citation"]
    warning = next(row for row in result["internal_warnings"] if row["deadline_rule_id"] == "DL-01")
    assert warning["due_at"] < first["due_at"]
    next_due = api.get("/applications", OFFICER).json()["items"][0]["next_deadline"]
    assert next_due["due_at"] == min(
        r["due_at"] for r in legal.values() if r["status"] == "open" and r["due_at"] and r["method"] != "not_before"
    )
    assert result["earliest_consummation"] == {"date": None, "rows": []}
    states = {row["deadline_rule_id"]: row["state"] for row in result["conditions"]}
    assert "DL-03" not in states  # A dated duty stays in the legal deadlines, not the closing conditions.
    assert legal["DL-03"]["status"] == "open"
    assert states["DL-24"] == "not_applicable"


@pytest.mark.operation("deadlines.list")
def test_earliest_consummation_names_the_rows_that_give_it(api):
    prepare(api)
    with open_session(api.db) as rt:
        record_event(rt, "s01-app-1", "EV-05", by=OFFICER)
    result = api.get(f"{APP}/deadlines", OFFICER).json()
    earliest = result["earliest_consummation"]
    assert earliest["date"]
    assert [row["deadline_rule_id"] for row in earliest["rows"]] == ["DL-02"]
    assert earliest["rows"][0]["due_at"] == earliest["date"]
    assert {row["deadline_rule_id"]: row["status"] for row in result["legal"]}["DL-01"] == "met"


@pytest.mark.operation("deadlines.list")
def test_deadlines_of_an_unknown_application_is_404(api):
    response = api.get("/applications/none/deadlines", OFFICER)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("events.list")
def test_events_come_newest_first_with_both_times(api):
    prepare(api)
    items = api.get(f"{APP}/events", OFFICER).json()["items"]
    assert [item["event_type"] for item in items] == ["EV-03", "determinations_changed"]
    assert items[0]["recorded_by"] == OFFICER
    assert items[0]["occurred_at"] and items[0]["recorded_at"]
    assert isinstance(items[0]["payload"], dict)


@pytest.mark.operation("events.list")
def test_events_refusals(api):
    assert api.get("/applications/none/events", OFFICER).status_code == 404
    assert api.get(f"{APP}/events").status_code == 401


@pytest.mark.operation("tasks.list", "tasks.close")
def test_list_and_close_a_task(api):
    with open_session(api.db) as rt:
        task_id = open_task(rt, "s01-app-1", "check_file", "Check the file", spec_id="DT-1", ref="x")
    items = api.get(f"{APP}/tasks", OFFICER).json()["items"]
    assert [item["task_id"] for item in items] == [task_id]
    assert items[0]["title"] == "Check the file"
    assert items[0]["status"] == "open"

    closed = api.post(f"/tasks/{task_id}/close", {}, OFFICER)
    assert closed.status_code == 200, closed.text
    assert closed.json() == {"ok": True, "task_id": task_id, "status": "done"}
    assert api.get(f"{APP}/tasks", OFFICER).json() == {"items": []}
    done = api.get(f"{APP}/tasks", OFFICER, status="done").json()["items"]
    assert done[0]["closed_by"] == OFFICER
    assert len(api.get(f"{APP}/tasks", OFFICER, status="all").json()["items"]) == 1


@pytest.mark.operation("tasks.list", "tasks.close")
def test_task_refusals(api):
    bad = api.get(f"{APP}/tasks", OFFICER, status="later")
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "bad_request"
    assert api.get("/applications/none/tasks", OFFICER).status_code == 404
    missing = api.post("/tasks/99999/close", {}, OFFICER)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    assert api.post("/tasks/1/close", {}).status_code == 401
