"""Request help for an open, specifically mapped application stop."""

import sqlite3
from contextlib import contextmanager

from los.errors import FactError, WorkflowError
from los.operations.registry import REGISTRY, Call, NotFound, operation
from los.operations.stop_advice import advice
from los.rules import determinations
from los.workflow.gates import check
from los.workflow.tasks import open_task


@contextmanager
def _serialized_request(conn):
    """Take the write reservation before reading the source stop."""
    if conn.in_transaction:
        raise WorkflowError("Retry this request outside another transaction.")
    try:
        conn.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as exc:
        if "locked" in str(exc).lower() or "busy" in str(exc).lower():
            raise WorkflowError("The task is being updated. Try again.") from exc
        raise
    try:
        yield
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


@operation(
    "tasks.request_role",
    "POST",
    "/applications/{application_id}/tasks/request-role",
    summary="Ask a role to address an open application stop",
    roles=("loan_officer", "underwriter", "customer_service_rep", "approver", "closer", "compliance"),
    body={"gate_id": "Text", "blocker_code": "Text"},
)
def request_role(call: Call) -> dict:
    """Create one attributed task from a current mapped stop; it does not clear the stop."""
    app = call.path["application_id"]
    if not call.rt.conn.execute("SELECT 1 FROM application WHERE id=?", (app,)).fetchone():
        raise NotFound("There is no such application.")
    code, gate = call.body["blocker_code"], call.body["gate_id"]
    if (gate, code) != ("G-03", "G03_ORGANIZATION_MISSING"):
        raise FactError("This stop does not have a supported role request.")
    mapped = advice(code)
    target = REGISTRY.get(mapped["operation"]) if mapped else None
    if not target or mapped["role"] not in target.roles:
        raise FactError("The assigned role cannot perform this action.")
    actor = call.user["user_id"]
    ref = f"{gate}:{code}:{mapped['role']}:{actor}"
    with _serialized_request(call.rt.conn):
        if not any(b.code == code for b in check(call.rt, gate, app, decision="approve").blockers):
            raise FactError("This stop is no longer open for this application.")
        task_id = open_task(call.rt, app, "role_request", mapped["text"], spec_id="028", ref=ref)
        call.rt.conn.execute(
            "INSERT OR IGNORE INTO role_task_request VALUES (?, ?, ?, ?, ?, ?, ?)",
            (task_id, app, actor, mapped["role"], gate, code, mapped["operation"]),
        )
    return {"task_id": task_id, "target_role": mapped["role"], "operation": mapped["operation"]}


@operation(
    "tasks.request_purpose_review",
    "POST",
    "/applications/{application_id}/tasks/{task_id}/request-purpose-review",
    summary="Ask a Loan Officer to review a current purpose-analysis task",
    roles=("loan_officer", "underwriter", "customer_service_rep", "approver", "closer", "compliance"),
    body={},
)
def request_purpose_review(call: Call) -> dict:
    """Create an attributed request for an existing current purpose-analysis task."""
    app, raw = call.path["application_id"], call.path["task_id"]
    if not call.rt.conn.execute("SELECT 1 FROM application WHERE id=?", (app,)).fetchone():
        raise NotFound("There is no such application.")
    with _serialized_request(call.rt.conn):
        source = call.rt.conn.execute(
            "SELECT kind,ref,status FROM task WHERE application_id=? AND task_id=?",
            (app, int(raw) if raw.isdigit() else -1),
        ).fetchone()
        if source is None:
            raise NotFound("There is no such task on this application.")
        rule, sep, request = source["ref"].partition(":")
        current = determinations.current(call.rt.conn, "AR-01", request) if sep and rule == "AR-01" else None
        if (
            source["kind"] != "review_purpose_analysis"
            or source["status"] != "open"
            or current is None
            or current.outcome != "indeterminate"
            or not call.rt.conn.execute(
                "SELECT 1 FROM credit_request WHERE id=? AND application_id=?", (request, app)
            ).fetchone()
        ):
            raise FactError("This purpose-analysis task is not currently open for this application.")
        target = REGISTRY.get("purpose_analysis.record")
        if not target or "loan_officer" not in target.roles:
            raise FactError("The assigned role cannot record this analysis.")
        actor = call.user["user_id"]
        code = f"purpose:{raw}:{request}"
        ref = f"{code}:loan_officer:{actor}"
        task_id = open_task(
            call.rt, app, "role_request", "Review the credit request purpose analysis.", spec_id="AR-01", ref=ref
        )
        call.rt.conn.execute(
            "INSERT OR IGNORE INTO role_task_request VALUES (?, ?, ?, ?, ?, ?, ?)",
            (task_id, app, actor, "loan_officer", "task", code, "purpose_analysis.record"),
        )
    return {"task_id": task_id, "target_role": "loan_officer", "operation": "purpose_analysis.record"}
