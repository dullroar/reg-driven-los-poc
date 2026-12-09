"""Record the evidence for one consumer's score notice route."""

from los.operations.registry import Call, operation
from los.services import score_notice_basis


@operation(
    "score_notice_basis.record",
    "POST",
    "/applications/{application_id}/score-notice-basis",
    summary="Record the evidence for one consumer's score notice",
    roles=("loan_officer", "underwriter", "compliance"),
    body={"credit_request_id": "Id", "party_id": "Id", "evidence": "Object"},
)
def record(call: Call) -> dict:
    """Record a staff attestation and return its immutable event and current route."""
    app = call.path["application_id"]
    request = call.body["credit_request_id"]
    party = call.body["party_id"]
    event_id = score_notice_basis.record_basis(
        call.rt, app, request, party, call.body["evidence"], by=call.user["user_id"]
    )
    return {"event_id": event_id, "basis": score_notice_basis.resolve(call.rt, app, request, party)}
