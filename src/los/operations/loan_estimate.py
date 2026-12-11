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
    body={"evidence_document_id": "Id", "creditor_address": "Text", "cost_offer_expires_at": "Timestamp"},
)
@implements("N-08")
def record_loan_estimate_evidence(call: Call) -> dict:
    """Record the address and cost-offer expiry; this record alone is not a complete disclosure."""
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
    address = body["creditor_address"]
    expiry = body["cost_offer_expires_at"]
    if not isinstance(address, str) or not address.strip():
        raise FactError("The creditor address is required.")
    if expiry.tzinfo is None or expiry.utcoffset() is None:
        raise FactError("The closing cost offer expiry needs a time zone.")
    event = record_event(
        rt,
        app,
        EVIDENCE,
        by=call.user["user_id"],
        payload={
            "credit_request_id": request,
            "creditor_address": address,
            "cost_offer_expires_at": expiry.isoformat(),
        },
        evidence=[document],
    )
    return {"event_id": event.event_id}
