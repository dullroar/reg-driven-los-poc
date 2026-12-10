"""Record or confirm a primary-purpose analysis."""

from los.operations.registry import Call, NotFound, operation
from los.services.purpose_analysis import record_analysis


@operation(
    "purpose_analysis.record",
    "POST",
    "/credit-requests/{credit_request_id}/purpose-analysis",
    summary="Record or confirm the primary-purpose analysis",
    roles=("loan_officer", "underwriter"),
    body={"confirm_previous": "Bool?", "conclusion": "Text?", "reasons": "Text?"},
)
def record(call: Call) -> dict:
    """Record a conclusion and reasons, or set `confirm_previous` to true to confirm the prior analysis.

    The acting user and current allocation versions are recorded by the server. Result: `ok`,
    `credit_request_id`, `fact_id`, and `changed`. 404 for an unknown request; 422 for invalid inputs.
    """
    request_id = call.path["credit_request_id"]
    if call.rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ?", (request_id,)).fetchone() is None:
        raise NotFound(f"there is no credit request {request_id}")
    fact, changed = record_analysis(
        call.rt,
        request_id,
        by=call.user["user_id"],
        conclusion=call.body.get("conclusion"),
        reasons=call.body.get("reasons"),
        confirm_previous=call.body.get("confirm_previous", False),
    )
    return {"ok": True, "credit_request_id": request_id, "fact_id": fact.fact_id, "changed": changed}
