"""Loan operations: book a loan and read its origination snapshot.

Specification Part II sections 7.3 (G-07) and 10 (IC-3, 202). An operation here reads the call and calls one
workflow function.
"""

from __future__ import annotations

import json

from los.errors import ControlError
from los.operations.closing import gate_blocked_from
from los.operations.registry import Call, NotFound, operation
from los.workflow import closing as closing_workflow
from los.workflow.gates.g05_g07 import loan_request
from los.workflow.states import status_of


def _require_loan(call: Call, loan_id: str) -> str:
    found = loan_request(call.rt, loan_id)
    if found is None:
        raise NotFound(f"there is no loan {loan_id}")
    return found[1]


@operation(
    "loans.book",
    "POST",
    "/loans/{loan_id}/book",
    summary="Book a loan",
    roles=("closer",),
    body={"booked_terms": "Object", "classification": "Object"},
)
def book_loan(call: Call) -> dict:
    """Result: `{"ok": true, "loan_id", "status"}`; `status` is the status of the application. `booked_terms`
    has the seven fields of the term set as text. `classification` has `gl_account_map`, `call_report_category`,
    `cecl_segment` and `risk_weight`. 404 for an unknown loan. 409 `gate_blocked` with the blockers of G-07 (for
    example `G07_TERMS_DIFFER`); nothing is kept. 409 `workflow` when the application is not `funded`."""
    loan_id = call.path["loan_id"]
    application_id = _require_loan(call, loan_id)
    try:
        closing_workflow.book(
            call.rt, loan_id, call.body["booked_terms"], call.body["classification"], by=call.user["user_id"]
        )
    except ControlError as error:
        if "G-07" in error.spec_ids:
            raise gate_blocked_from(error.message, "G-07") from error
        raise
    return {"ok": True, "loan_id": loan_id, "status": status_of(call.rt, application_id)}


@operation(
    "loans.snapshot",
    "GET",
    "/loans/{loan_id}/snapshot",
    summary="The origination snapshot of a loan, as stored at booking",
)
def get_snapshot(call: Call) -> dict:
    """Result: `{"loan_id", "written_at", "written_by", "content"}`. `content` is the stored JSON, unchanged: the
    facts, the determinations, the ratings, the pricing and the three term sets. 404 for an unknown loan or a
    loan with no snapshot (it is not booked)."""
    loan_id = call.path["loan_id"]
    _require_loan(call, loan_id)
    row = call.rt.conn.execute(  # read model
        "SELECT written_at, written_by, content FROM origination_snapshot WHERE loan_id = ?", (loan_id,)
    ).fetchone()
    if row is None:
        raise NotFound(f"the loan {loan_id} has no origination snapshot")
    return {
        "loan_id": loan_id,
        "written_at": row["written_at"],
        "written_by": row["written_by"],
        "content": json.loads(row["content"]),
    }
