"""Request-scoped ATR calculation evidence operations."""

from los.operations.registry import Call, NotFound, operation
from los.services import dti


def _application(call, request_id):
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (request_id,)).fetchone()
    if row is None:
        raise NotFound(f"there is no credit request {request_id}")
    return row["application_id"]


@operation(
    "underwriting.preview_dti",
    "GET",
    "/credit-requests/{credit_request_id}/dti",
    summary="Read the current ATR debt-to-income calculation and its evidence",
    roles=("underwriter", "approver", "examiner"),
)
def preview(call: Call) -> dict:
    """Return the current calculation ID, status, amounts, components, exclusions and source versions.

    Status is missing, incomplete, complete or stale. A stale calculation has changed request or pricing facts.
    404 for an unknown credit request.
    """
    request = call.path["credit_request_id"]
    return dti.preview(call.rt, _application(call, request), request)


@operation(
    "underwriting.record_dti",
    "POST",
    "/credit-requests/{credit_request_id}/dti",
    summary="Record ATR debt-to-income evidence and calculate its result",
    roles=("underwriter", "approver"),
    body={"evidence": "Object"},
)
def record(call: Call) -> dict:
    """Record a versioned evidence object and return the calculation preview.

    Evidence has loan, income and debts, plus income_complete and debt_complete confirmations. Loan terms have
    type, source, verification and payment inputs. Income and debt items have description, amount, months, source
    and verification. Verified income and debt require a supporting_document_id linked to the application. A debt
    stated on the application may use application_disclosed with its supporting_document_id, a linked
    credit_report_document_id, and absent_from_credit_report true. Rates are decimal fractions.
    404 for an unknown request; 422 for a malformed evidence object.
    """
    request = call.path["credit_request_id"]
    return dti.record(call.rt, _application(call, request), request, call.body["evidence"], by=call.user["user_id"])
