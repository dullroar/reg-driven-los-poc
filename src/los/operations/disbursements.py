"""Disbursement operations: list, authorize, change the payee and release.

Specification Part II sections 7.3 (G-06) and 10 (203). An operation here reads the call and calls one workflow
function. The list shows the blockers of gate G-06 for each disbursement that is not released.
"""

from __future__ import annotations

from typing import Any

from los.operations.closing import blocker_data, require_application
from los.operations.registry import Call, GateBlocked, NotFound, operation
from los.workflow import closing as closing_workflow
from los.workflow.gates import check
from los.workflow.states import status_of

# The blockers that the separation of duties raises. The workflow function refuses them as a control (403).
DUTY_CODES = ("G06_AUTHORIZER_IS_RELEASER", "G06_PAYEE_CHANGER_IS_RELEASER")
FACTS = ("amount", "payee", "payee_verification", "authorized_by", "released_by", "released_at", "nominal")


def _application_of(call: Call, disbursement_id: str) -> str:
    row = call.rt.conn.execute(  # read model
        "SELECT c.application_id AS application_id FROM disbursement d JOIN loan l ON l.id = d.loan_id"
        " JOIN credit_request c ON c.id = l.credit_request_id WHERE d.id = ?",
        (disbursement_id,),
    ).fetchone()
    if row is None:
        raise NotFound(f"there is no disbursement {disbursement_id}")
    return row["application_id"]


def _item(call: Call, row: Any, application_id: str) -> dict[str, Any]:
    rt = call.rt
    facts = {name: rt.store.get("disbursement", row["id"], name) for name in FACTS}
    item: dict[str, Any] = {"disbursement_id": row["id"], "loan_id": row["loan_id"]}
    for name, fact in facts.items():
        item[name] = None if fact is None else fact.value
    item["payee_changed_by"] = None if facts["payee"] is None else facts["payee"].collected_by
    released = item["released_by"] is not None
    item["state"] = "released" if released else "authorized"
    item["blockers"] = []
    if not released:
        result = check(rt, "G-06", application_id, disbursement_id=row["id"], released_by=call.user["user_id"])
        item["blockers"] = blocker_data(result)
    return item


@operation(
    "disbursements.list",
    "GET",
    "/applications/{application_id}/disbursements",
    summary="The disbursements of an application with their state and the blockers of gate G-06",
)
def list_disbursements(call: Call) -> dict:
    """Result: `{"items": [...]}`. Each item has `disbursement_id`, `loan_id`, `amount`, `payee`,
    `payee_verification`, `authorized_by`, `released_by`, `released_at`, `nominal`, `payee_changed_by`, `state`
    (`authorized` or `released`) and `blockers`. `blockers` lists what stops the release by the calling user
    (a list of `{"code", "text", "spec_id"}`); it is empty for a released item. 404 for an unknown application."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    rows = call.rt.conn.execute(  # read model
        "SELECT d.id AS id, d.loan_id AS loan_id FROM disbursement d JOIN loan l ON l.id = d.loan_id"
        " JOIN credit_request c ON c.id = l.credit_request_id WHERE c.application_id = ?"
        " ORDER BY d.created_at, d.rowid",
        (application_id,),
    ).fetchall()
    return {"items": [_item(call, row, application_id) for row in rows]}


@operation(
    "disbursements.authorize",
    "POST",
    "/applications/{application_id}/disbursements",
    summary="Authorize a disbursement",
    roles=("funding_authorizer",),
    body={
        "loan_id": "Id",
        "amount": "Money",
        "payee": "Text",
        "payee_verification": "Text?",
        "purpose_allocation_id": "Id?",
        "nominal": "Bool?",
    },
)
def authorize_disbursement(call: Call) -> dict:
    """Result: `{"ok": true, "disbursement_id", "loan_id"}`. 404 for an unknown application. 422 `invalid_fact`
    for an amount that is not above zero, an empty payee, or a loan that is not a loan of the application. The
    gate G-06 runs at the release; read the blockers with `disbursements.list`."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    loan_id = call.body["loan_id"]
    owned = call.rt.conn.execute(  # read model
        "SELECT 1 FROM loan l JOIN credit_request c ON c.id = l.credit_request_id"
        " WHERE l.id = ? AND c.application_id = ?",
        (loan_id, application_id),
    ).fetchone()
    if owned is None:
        raise NotFound(f"there is no loan {loan_id} of the application {application_id}")
    disbursement_id = closing_workflow.authorize_disbursement(
        call.rt,
        loan_id,
        call.body["amount"],
        call.body["payee"],
        by=call.user["user_id"],
        purpose_allocation_id=call.body.get("purpose_allocation_id"),
        payee_verification=call.body.get("payee_verification"),
        nominal=bool(call.body.get("nominal", False)),
    )
    return {"ok": True, "disbursement_id": disbursement_id, "loan_id": loan_id}


@operation(
    "disbursements.change_payee",
    "POST",
    "/disbursements/{disbursement_id}/payee",
    summary="Change the payee of a disbursement that is not released",
    roles=("funding_authorizer",),
    body={"payee": "Text", "payee_verification": "Text", "reason": "Text"},
)
def change_payee(call: Call) -> dict:
    """Result: `{"ok": true, "disbursement_id"}`. 404 for an unknown disbursement. 409 `workflow` when it is
    released. 422 `invalid_fact` for an empty field."""
    disbursement_id = call.path["disbursement_id"]
    _application_of(call, disbursement_id)
    closing_workflow.change_payee(
        call.rt,
        disbursement_id,
        call.body["payee"],
        by=call.user["user_id"],
        payee_verification=call.body["payee_verification"],
        reason=call.body["reason"],
    )
    return {"ok": True, "disbursement_id": disbursement_id}


@operation(
    "disbursements.release",
    "POST",
    "/disbursements/{disbursement_id}/release",
    summary="Release a disbursement",
    roles=("funding_releaser",),
    body={},
)
def release_disbursement(call: Call) -> dict:
    """Result: `{"ok": true, "disbursement_id", "status"}`. 404 for an unknown disbursement. 409 `gate_blocked`
    with the blockers of G-06. 403 `control` when the releaser is the authorizer or the user who changed the
    payee (203). 409 `workflow` when it is released already."""
    disbursement_id = call.path["disbursement_id"]
    application_id = _application_of(call, disbursement_id)
    result = check(call.rt, "G-06", application_id, disbursement_id=disbursement_id, released_by=call.user["user_id"])
    if not result.passed and not any(b.code in DUTY_CODES for b in result.blockers):
        raise GateBlocked(result)
    closing_workflow.release_disbursement(call.rt, disbursement_id, by=call.user["user_id"])
    return {"ok": True, "disbursement_id": disbursement_id, "status": status_of(call.rt, application_id)}
