"""Underwriting operations: the standard results, the exceptions, the credit narrative and the scorecard.

Specification Part II sections 3.11 and 10 (CD-1). The code computes no standard: the underwriter records the
results. The scorecard gives a recommendation, not a decision. An operation here reads the call and calls a
service function.
"""

from __future__ import annotations

from typing import Any

from los.operations.closing import require_application
from los.operations.registry import Call, NotFound, operation
from los.services import decision as decision_service
from los.services import scorecard as scorecard_service
from los.services import underwriting as underwriting_service

MONITORING_LINE = "held apart from the credit file"


@operation(
    "underwriting.get",
    "GET",
    "/applications/{application_id}/underwriting",
    summary="The standard results and the exceptions on file",
    roles=("underwriter", "approver", "examiner"),
)
def get_underwriting(call: Call) -> dict:
    """Result: `{"application_id", "standards", "exceptions", "credit_narrative", "monitoring_information"}`.
    `standards` is a list of `{"standard", "measured", "threshold", "met"}`. `exceptions` is a list of
    `{"standard", "compensating_factors"}`. `credit_narrative` is the text before the decision, or null.
    `monitoring_information` is the one line `held apart from the credit file`. 404 for an unknown application."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    found: dict[str, Any] = underwriting_service.get(call.rt, application_id)
    return {
        "application_id": application_id,
        **found,
        "credit_narrative": decision_service.narrative(call.rt, application_id),
        "monitoring_information": MONITORING_LINE,
    }


@operation(
    "underwriting.scorecard",
    "GET",
    "/credit-requests/{credit_request_id}/scorecard",
    summary="The recommendation of the scorecard for a credit request",
    roles=("loan_officer", "underwriter", "approver", "compliance", "examiner"),
)
def get_scorecard(call: Call) -> dict:
    """Result: `{"application_id", "credit_request_id", "recommendation", "reason", "amount", "scores" (a list of
    `{"party_id", "score", "credit_report_id"}`, one for each borrower), "limits" (`{"enabled", "max_amount",
    "approve_min_score", "refer_min_score"}` or null), "denial_reasons" (codes of `DenialReason` for `decline`)}`.
    `recommendation` is `approve`, `refer`, `decline` or `not_scored`. It is not a decision. `amount` is the total
    of all credit requests of the application. 404 for an unknown credit request."""
    credit_request_id = call.path["credit_request_id"]
    row = call.rt.conn.execute(  # read model
        "SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)
    ).fetchone()
    if row is None:
        raise NotFound(f"there is no credit request {credit_request_id}")
    found = scorecard_service.evaluate(call.rt, row["application_id"])
    limits = found.limits
    return {
        "application_id": row["application_id"],
        "credit_request_id": credit_request_id,
        "recommendation": found.recommendation.result,
        "reason": found.recommendation.reason,
        "amount": found.amount,
        "scores": [
            {"party_id": b.party_id, "score": b.score, "credit_report_id": b.credit_report_id} for b in found.borrowers
        ],
        "limits": None
        if limits is None
        else {
            "enabled": limits.enabled,
            "max_amount": limits.max_amount,
            "approve_min_score": limits.approve_min_score,
            "refer_min_score": limits.refer_min_score,
        },
        "denial_reasons": list(found.denial_reasons),
    }


@operation(
    "underwriting.record_narrative",
    "POST",
    "/applications/{application_id}/underwriting/narrative",
    summary="Write or change the credit narrative before the decision",
    roles=("underwriter",),
    body={"credit_narrative": "Text"},
)
def record_narrative(call: Call) -> dict:
    """Result: `{"ok": true, "application_id"}`. In the fact history the source is `staff_observed` and the
    authenticated writer is `collected_by`. A decision inherits the author when it copies that text (requirement
    042). 404 for an unknown application. 409 `workflow` after the decision. 422 `invalid_fact` for an empty text."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    decision_service.record_narrative(call.rt, application_id, call.body["credit_narrative"], by=call.user["user_id"])
    return {"ok": True, "application_id": application_id}


@operation(
    "underwriting.record_standards",
    "POST",
    "/applications/{application_id}/underwriting/standards",
    summary="Record the result of each underwriting standard",
    roles=("underwriter", "approver"),
    body={"standards": "List"},
)
def record_standards(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "count"}`. `standards` is a list of `{"standard", "measured",
    "threshold", "met"}`; `met` is true or false. A second result for one standard replaces the first in `get`. 404
    for an unknown application. 422 `invalid_fact` for an item with no name or a `met` that is not true or false."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    standards = call.body["standards"]
    underwriting_service.record_standards(call.rt, application_id, standards, by=call.user["user_id"])
    return {"ok": True, "application_id": application_id, "count": len(standards)}


@operation(
    "underwriting.add_exception",
    "POST",
    "/applications/{application_id}/underwriting/exceptions",
    summary="Record an exception to a standard that is not met",
    roles=("underwriter", "approver"),
    body={"standard": "Text", "compensating_factors": "Text"},
)
def add_exception(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "exception_id"}`. The exception has no approver yet: the user who
    records the decision approves it (CD-1). 404 for an unknown application. 422 `invalid_fact` for a standard with
    no result on file, a standard that is met, or empty compensating factors."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    exception_id = underwriting_service.add_exception(
        call.rt,
        application_id,
        standard=call.body["standard"],
        compensating_factors=call.body["compensating_factors"],
        by=call.user["user_id"],
    )
    return {"ok": True, "application_id": application_id, "exception_id": exception_id}
