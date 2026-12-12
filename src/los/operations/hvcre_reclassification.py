"""Authorized HVCRE reclassification."""

from los.operations.registry import Call, NotFound, operation
from los.services.hvcre_reclassification import reclassifications, reclassify


@operation(
    "hvcre.reclassify",
    "POST",
    "/credit-requests/{credit_request_id}/hvcre-reclassification",
    summary="Record an HVCRE reclassification",
    roles=("approver",),
    body={
        "collateral_id": "Id",
        "completion_evidence": "Object",
        "cash_flow_evidence": "Object",
        "underwriting_criterion": "Object",
        "current_exposure": "Object",
        "weight_basis": "Object?",
    },
)
def record(call: Call) -> dict:
    """Record two scoped findings and the authorized act; return its ID and the supported new risk weight."""
    request_id = call.path["credit_request_id"]
    if call.rt.conn.execute("SELECT 1 FROM credit_request WHERE id=?", (request_id,)).fetchone() is None:
        raise NotFound(f"There is no credit request {request_id}.")
    return reclassify(call.rt, request_id, by=call.user["user_id"], **call.body)


@operation(
    "hvcre.reclassifications",
    "GET",
    "/credit-requests/{credit_request_id}/hvcre-reclassifications",
    summary="Read authorized HVCRE reclassification history",
    roles=("loan_officer", "customer_service_rep", "underwriter", "approver", "closer", "compliance", "examiner"),
)
def list_reclassifications(call: Call) -> dict:
    """Return event-backed reclassification history and current determination; 404 for an unknown request."""
    request_id = call.path["credit_request_id"]
    if call.rt.conn.execute("SELECT 1 FROM credit_request WHERE id=?", (request_id,)).fetchone() is None:
        raise NotFound(f"There is no credit request {request_id}.")
    return reclassifications(call.rt, request_id)
