"""Closing operations: the blockers of gate G-05, the executed terms and consummation.

Specification Part II sections 3.11, 7.3 (G-05) and 10 (201). An operation here reads the call and calls one
workflow function. The gate result is data: `closing.get` shows each blocker before the client tries to close.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from los.errors import WorkflowError
from los.operations.registry import BadRequest, Call, GateBlocked, NotFound, operation
from los.operations.stop_advice import advice
from los.workflow import closing as closing_workflow
from los.workflow.gates import Blocker, GateResult, check
from los.workflow.states import status_of
from los.workflow.terms import STAGES, current_terms, reconcile

# The groups of G-05 blockers, by the start of the blocker code.
GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("determinations", ("G05_INDETERMINATE",)),
    ("waiting_periods", ("G05_BEFORE_EARLIEST",)),
    ("disclosures", ("DL-13", "DL-14", "DL-15", "DL-16", "DL-17", "DL-24", "DL-25")),
    ("flood", ("DL-26", "DL-27", "DL-28", "DL-29")),
    ("stock", ("G05_AT_RISK",)),
    ("evidence", ("G05_JOINT_INTENT", "G05_SIGNING_AUTHORITY")),
    ("terms", ("G05_TERMS",)),
)
# A blocker code in a message of `ControlError`: `CODE: text; CODE: text`.
_CODE = re.compile(r"(?:^|; )(?=[A-Za-z0-9\-]+_[A-Z0-9_]+: )")


def require_application(call: Call, application_id: str) -> None:
    """Raise `NotFound` when the application does not exist."""
    # read model
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")


def blocker_data(result: GateResult) -> list[dict[str, Any]]:
    """The blockers of a gate result as plain data: `code`, `text`, `spec_id`."""
    return [
        {"code": b.code, "text": b.text, "spec_id": b.spec_id, "next_step": advice(b.code)} for b in result.blockers
    ]


def gate_blocked_from(message: str, gate_id: str) -> GateBlocked:
    """Build the 409 error from the message of the `ControlError` that a workflow function raises for a gate."""
    text = message.split(": ", 1)[1] if message.startswith("The gate ") else message
    pieces = [piece for piece in _CODE.split(text) if piece]
    blockers = []
    for piece in pieces:
        code, _, detail = piece.partition(": ")
        blockers.append(Blocker(code, detail, gate_id))
    return GateBlocked(GateResult(False, tuple(blockers)))


def _day(call: Call, text: str | None) -> date:
    if not text:
        return call.rt.clock.today()
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise BadRequest("consummation_date is not a date", {"consummation_date": "use YYYY-MM-DD"}) from None


def _group(blockers: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {name: [] for name, _ in GROUPS}
    groups["other"] = []
    for blocker in blockers:
        for name, starts in GROUPS:
            if blocker["code"].startswith(starts):
                groups[name].append(blocker)
                break
        else:
            groups["other"].append(blocker)
    return groups


def _terms_view(call: Call, credit_request_id: str) -> dict[str, Any]:
    rt = call.rt
    view: dict[str, Any] = {"credit_request_id": credit_request_id}
    for stage in STAGES:
        view[stage] = current_terms(rt, credit_request_id, stage)
    try:
        view["differences"] = [
            {"field": d.field, "approved": d.value_a, "executed": d.value_b}
            for d in reconcile(rt, credit_request_id, "approved", "executed")
        ]
    except WorkflowError:
        view["differences"] = None  # one of the two term sets is not recorded
    return view


@operation(
    "closing.get",
    "GET",
    "/applications/{application_id}/closing",
    summary="The blockers of gate G-05 and the approved terms beside the executed terms",
)
def get_closing(call: Call) -> dict:
    """Result: `{"application_id", "status", "consummation_date", "passed", "blockers", "groups", "terms",
    "loans"}`. `consummation_date` is the query value or today. `blockers` is a list of `{"code", "text",
    "spec_id"}`. `groups` has the lists `determinations`, `waiting_periods`, `disclosures`, `flood`, `stock`,
    `evidence`, `terms` and `other`. `terms` has one item for each credit request: `credit_request_id`,
    `approved`, `executed`, `booked` (a term set or null) and `differences` (a list of `{"field", "approved",
    "executed"}`, or null when a term set is missing). `loans` is a list of `{"credit_request_id",
    "loan_id"}`. 404 for an unknown application."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    day = _day(call, call.query.get("consummation_date"))
    result = check(call.rt, "G-05", application_id, consummation_date=day)
    blockers = blocker_data(result)
    requests = call.rt.conn.execute(  # read model
        "SELECT c.id AS credit_request_id, l.id AS loan_id FROM credit_request c"
        " LEFT JOIN loan l ON l.credit_request_id = c.id WHERE c.application_id = ? ORDER BY c.rowid",
        (application_id,),
    ).fetchall()
    return {
        "application_id": application_id,
        "status": status_of(call.rt, application_id),
        "consummation_date": day,
        "passed": result.passed,
        "blockers": blockers,
        "groups": _group(blockers),
        "terms": [_terms_view(call, row["credit_request_id"]) for row in requests],
        "loans": [{"credit_request_id": row["credit_request_id"], "loan_id": row["loan_id"]} for row in requests],
    }


@operation(
    "closing.record_executed_terms",
    "POST",
    "/credit-requests/{credit_request_id}/executed-terms",
    summary="Record the terms of the executed documents",
    roles=("closer",),
    body={"terms": "Object"},
)
def record_executed_terms(call: Call) -> dict:
    """Result: `{"ok": true, "credit_request_id", "term_set_id"}`. `terms` has `amount`, `rate`, `maturity_date`,
    `first_payment_date`, `accrual_basis`, `payment_frequency` and `payment_amount`, as text. 404 for an unknown
    credit request. 422 `invalid_fact` for a missing or bad field."""
    credit_request_id = call.path["credit_request_id"]
    # read model
    if call.rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone() is None:
        raise NotFound(f"there is no credit request {credit_request_id}")
    term_set_id = closing_workflow.record_executed_terms(
        call.rt, credit_request_id, call.body["terms"], by=call.user["user_id"]
    )
    return {"ok": True, "credit_request_id": credit_request_id, "term_set_id": term_set_id}


@operation(
    "closing.consummate",
    "POST",
    "/applications/{application_id}/consummate",
    summary="Consummate the loans of an application",
    roles=("closer",),
    body={"consummation_date": "Date"},
)
def consummate(call: Call) -> dict:
    """Result: `{"application_id", "status", "loan_ids"}`. 404 for an unknown application. 409 `gate_blocked` with
    the blockers of G-05. 409 `workflow` when the commitment was not accepted or the date is in the future."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    day = call.body["consummation_date"]
    if status_of(call.rt, application_id) == "closing_prep" and day <= call.rt.clock.today():
        result = check(call.rt, "G-05", application_id, consummation_date=day)
        if not result.passed:
            raise GateBlocked(result)
    loan_ids = closing_workflow.consummate(call.rt, application_id, by=call.user["user_id"], consummation_date=day)
    return {"application_id": application_id, "status": status_of(call.rt, application_id), "loan_ids": loan_ids}
