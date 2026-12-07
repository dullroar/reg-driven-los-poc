"""Underwriting operations: the standard results and the exceptions on file before the decision.

Specification Part II sections 3.11 and 10 (CD-1). The code computes no standard: the underwriter records the
results. An operation here reads the call and calls one function of `los.services.underwriting`.
"""

from __future__ import annotations

from typing import Any

from los.operations.closing import require_application
from los.operations.registry import Call, operation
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
    """Result: `{"application_id", "standards", "exceptions", "monitoring_information"}`. `standards` is a list of
    `{"standard", "measured", "threshold", "met"}`. `exceptions` is a list of `{"standard", "compensating_factors"}`.
    `monitoring_information` is the one line `held apart from the credit file`. 404 for an unknown application."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    found: dict[str, Any] = underwriting_service.get(call.rt, application_id)
    return {"application_id": application_id, **found, "monitoring_information": MONITORING_LINE}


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
