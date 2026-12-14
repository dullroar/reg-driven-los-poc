"""A scoped, explicitly requested independent review."""

from los.errors import RestrictedError
from los.operations.registry import Call, NotFound, operation
from los.review.client import review
from los.runtime import Runtime


def review_role(user: dict) -> str | None:
    roles = set(user["roles"]) & {"loan_officer", "examiner"}
    return next(iter(roles)) if len(roles) == 1 else None


def can_review_application(rt: Runtime, user: dict, application_id: str, role: str | None) -> bool:
    if role == "examiner":
        return True
    if role != "loan_officer":
        return False
    assignment = rt.store.get("application", application_id, "assigned_officer_user_id")
    return assignment is not None and assignment.value == user["user_id"]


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
    role = review_role(call.user)
    if role is None:
        raise RestrictedError("Select one authorized review role.")
    app, request = call.path["application_id"], call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row["application_id"] != app:
        raise NotFound("application or credit request not found")
    if not can_review_application(call.rt, call.user, app, role):
        raise RestrictedError("The loan officer is not assigned to this application.")
    return review(call.rt, app, request, role)
