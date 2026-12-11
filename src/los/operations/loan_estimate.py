"""Record documented supplemental facts for a Loan Estimate."""

from los.errors import FactError
from los.operations.registry import Call, operation
from los.spec import implements
from los.workflow.events import record_event, register_event_type

EVIDENCE = "loan_estimate_supplemental_evidence_recorded"
register_event_type(EVIDENCE, "Supplemental Loan Estimate evidence recorded")


@operation(
    "trid.record_loan_estimate_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/loan-estimate-evidence",
    summary="Record documented supplemental Loan Estimate facts",
    roles=("loan_officer", "compliance"),
    body={
        "evidence_document_id": "Id",
        "cost_offer_expires_at": "Timestamp?",
        "rate_locked": "Bool?",
        "rate_lock_expires_at": "Timestamp?",
    },
)
@implements("N-08")
def record_loan_estimate_evidence(call: Call) -> dict:
    """Record lock and offer facts; this record alone is not a complete disclosure."""
    rt = call.rt
    app, request = call.path["application_id"], call.path["credit_request_id"]
    body = call.body
    if (
        rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)).fetchone()
        is None
    ):
        raise FactError("The request does not belong to this application.")
    document = body["evidence_document_id"]
    if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document,)).fetchone() is None:
        raise FactError("The evidence document does not exist.")
    expiry = body.get("cost_offer_expires_at")
    if expiry is not None and (expiry.tzinfo is None or expiry.utcoffset() is None):
        raise FactError("The closing cost offer expiry needs a time zone.")
    locked = body.get("rate_locked")
    lock_expiry = body.get("rate_lock_expires_at")
    if locked is True and (lock_expiry is None or lock_expiry.tzinfo is None or lock_expiry.utcoffset() is None):
        raise FactError("A locked rate needs its expiry time and time zone.")
    if locked is not True and lock_expiry is not None:
        raise FactError("A rate lock expiry needs an established rate lock.")
    if locked is None and expiry is None:
        raise FactError("Enter rate lock or cost offer evidence.")
    event = record_event(
        rt,
        app,
        EVIDENCE,
        by=call.user["user_id"],
        payload={
            "credit_request_id": request,
            **({"rate_locked": locked} if locked is not None else {}),
            **({"rate_lock_expires_at": lock_expiry.isoformat()} if lock_expiry is not None else {}),
            **({"cost_offer_expires_at": expiry.isoformat()} if expiry is not None else {}),
        },
        evidence=[document],
    )
    return {"event_id": event.event_id}
