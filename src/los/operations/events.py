"""Event and task operations: the event log of an application and the work that a person must do (spec 6.2)."""

from __future__ import annotations

from typing import Any

from los.errors import RestrictedError
from los.operations.registry import BadRequest, Call, NotFound, operation
from los.workflow import tasks
from los.workflow.events import events_of

TASK_STATUSES = ("open", "done", "all")


def _application(call: Call) -> str:
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    return application_id


def _task(item: tasks.Task) -> dict[str, Any]:
    return {
        "task_id": item.task_id,
        "application_id": item.application_id,
        "kind": item.kind,
        "title": item.title,
        "spec_id": item.spec_id,
        "ref": item.ref,
        "due_at": item.due_at.isoformat() if item.due_at else None,
        "status": item.status,
        "created_at": item.created_at.isoformat(),
        "closed_at": item.closed_at.isoformat() if item.closed_at else None,
        "closed_by": item.closed_by,
    }


@operation(
    "events.list",
    "GET",
    "/applications/{application_id}/events",
    summary="List the event log of an application, newest first",
)
def list_events(call: Call) -> dict:
    """Result: `{"items": [{"event_id", "event_type", "occurred_at", "recorded_at", "recorded_by", "payload",
    "evidence_document_ids"}]}`. `occurred_at` is when it happened in the world; `recorded_at` is when the system
    learned of it. Newest first by `occurred_at`. 404 for an unknown application."""
    application_id = _application(call)
    items = [
        {
            "event_id": event.event_id,
            "event_type": event.event_type,
            "occurred_at": event.occurred_at.isoformat(),
            "recorded_at": event.recorded_at.isoformat(),
            "recorded_by": event.recorded_by,
            "payload": event.payload,
            "evidence_document_ids": list(event.evidence_document_ids),
        }
        for event in reversed(events_of(call.rt, application_id))
    ]
    return {"items": items}


@operation(
    "tasks.list",
    "GET",
    "/applications/{application_id}/tasks",
    summary="List the tasks of an application",
)
def list_tasks(call: Call) -> dict:
    """Query: `status` is `open` (default), `done` or `all`. Result: `{"items": [{"task_id", "application_id",
    "kind", "title", "spec_id", "ref", "due_at", "status", "created_at", "closed_at", "closed_by"}]}`, oldest
    first. A role request also names its target role, requester and permitted action. 400 `bad_request` for another
    status. 404 for an unknown application."""
    application_id = _application(call)
    status = call.query.get("status", "open")
    if status not in TASK_STATUSES:
        raise BadRequest(f"status must be one of: {', '.join(TASK_STATUSES)}", {"status": "not a task status"})
    items = tasks.tasks_of(call.rt, application_id, None if status == "all" else status)
    result = []
    for item in items:
        row = _task(item)
        if item.kind == "role_request":
            assigned = call.rt.conn.execute(
                "SELECT target_role, requester, repair_operation, blocker_code "
                "FROM role_task_request WHERE task_id=? AND application_id=?",
                (item.task_id, application_id),
            ).fetchone()
            if assigned is not None:
                row.update(dict(assigned))
        result.append(row)
    return {"items": result}


@operation(
    "tasks.close",
    "POST",
    "/tasks/{task_id}/close",
    summary="Close a task",
    roles=(
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "administrator",
    ),
    body={},
)
def close_task(call: Call) -> dict:
    """Result: `{"ok": true, "task_id", "status": "done"}`. A task that is done already stays as it is. 404 for
    an unknown task."""
    raw = call.path["task_id"]
    row = call.rt.conn.execute(  # read model
        "SELECT 1 FROM task WHERE task_id = ?", (int(raw) if raw.isdigit() else -1,)
    ).fetchone()
    if row is None:
        raise NotFound(f"there is no task {raw}")
    role_task = call.rt.conn.execute(
        "SELECT target_role FROM role_task_request WHERE task_id=?", (int(raw),)
    ).fetchone()
    if role_task is not None and role_task["target_role"] not in call.user["roles"]:
        raise RestrictedError("Only the assigned role can close this request.")
    tasks.close_task(call.rt, int(raw), by=call.user["user_id"])
    return {"ok": True, "task_id": int(raw), "status": "done"}
