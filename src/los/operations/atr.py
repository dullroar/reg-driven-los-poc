"""Read and record a credit request's ability-to-repay assessment."""

from los.operations.dti import _application
from los.operations.registry import Call, operation
from los.services import atr
from los.spec import implements


@operation(
    "underwriting.preview_atr",
    "GET",
    "/credit-requests/{credit_request_id}/atr",
    summary="Read ability-to-repay factors and portfolio QM status",
    roles=("underwriter", "approver", "examiner"),
)
def preview(call: Call) -> dict:
    """Return the evidence status, the recorded conclusion, and the independent portfolio QM result."""
    request = call.path["credit_request_id"]
    _application(call, request)
    return atr.preview(call.rt, request)


@operation(
    "underwriting.record_atr",
    "POST",
    "/credit-requests/{credit_request_id}/atr",
    summary="Record the Credit Analyst’s ability-to-repay conclusion",
    roles=("underwriter",),
    body={"evidence": "Object"},
)
@implements("AR-22")
def record(call: Call) -> dict:
    """Record the current calculation ID, reviewed loan terms, supporting records and underwriter conclusion.

    Evidence includes the application document ID, conclusion, rationale, review of income and expected changes,
    and the records for employment, simultaneous loans, mortgage obligations, debt and support, and credit history.
    The optional portfolio QM evidence uses separate qualification criteria. A calculation never signs a conclusion.
    """
    request = call.path["credit_request_id"]
    _application(call, request)
    return atr.record(call.rt, request, call.body["evidence"], by=call.user["user_id"])


@operation(
    "underwriting.record_atr_scope",
    "POST",
    "/credit-requests/{credit_request_id}/atr-scope",
    summary="Record documentary ability-to-repay scope",
    roles=("underwriter",),
    body={"exclusion": "Text", "document_id": "Id", "rationale": "Text"},
)
def record_scope(call: Call) -> dict:
    """Save a scope finding against the exact request, parties, purpose and security reviewed."""
    request = call.path["credit_request_id"]
    _application(call, request)
    return atr.record_scope(
        call.rt,
        request,
        call.body["exclusion"],
        call.body["document_id"],
        call.body["rationale"],
        by=call.user["user_id"],
    )
