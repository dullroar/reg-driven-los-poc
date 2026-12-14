"""A scoped, explicitly requested independent review."""

from los.errors import RestrictedError
from los.operations.registry import Call, NotFound, operation
from los.review.client import review


@operation(
    "compliance_review.get",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/compliance-review",
    summary="Request an independent review of one credit request",
    roles=("loan_officer", "examiner"),
)
def get_compliance_review(call: Call) -> dict:
    """Return a limited review, or an unavailable or stale state. No loan data changes."""
    if call.query:
        raise RestrictedError("This review does not accept caller options.")
    roles = set(call.user["roles"]) & {"loan_officer", "examiner"}
    if len(roles) != 1:
        raise RestrictedError("Select one authorized review role.")
    role = next(iter(roles))
    app, request = call.path["application_id"], call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row["application_id"] != app:
        raise NotFound("application or credit request not found")
    if role == "loan_officer":
        assignment = call.rt.store.get("application", app, "assigned_officer_user_id")
        if not assignment or assignment.value != call.user["user_id"]:
            raise RestrictedError("The loan officer is not assigned to this application.")
    return review(call.rt, app, request, role)
