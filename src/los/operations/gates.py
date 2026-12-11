"""Gate operation: the result of one gate now (specification Part II section 7.3, G-01 to G-07).

The operation runs the gate and changes nothing. A refusal is data: `passed` is false and each blocker names the
specification ID behind it. The gate decides; this module only reads the call.
"""

from __future__ import annotations

from datetime import date

from los.operations.closing import blocker_data, require_application
from los.operations.registry import BadRequest, Call, NotFound, operation
from los.workflow.gates import (
    check,
    g05_g07,  # noqa: F401 - registers G-05 to G-07
)

# The values that a gate reads besides the application: `(required query keys, optional query keys)`.
CONTEXT: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "G-01": (("credit_request_id", "fee_type"), ()),
    "G-02": ((), ("credit_request_id",)),
    "G-03": ((), ("decision",)),
    "G-04": (("decision_id",), ()),
    "G-05": ((), ("consummation_date",)),
    "G-06": (("disbursement_id",), ()),
    "G-07": (("loan_id",), ()),
}


@operation(
    "gates.check",
    "GET",
    "/applications/{application_id}/gates/{gate_id}",
    summary="The result of one gate now: passed and the blockers",
)
def check_gate(call: Call) -> dict:
    """Result: `{"application_id", "gate_id", "passed", "blockers"}`. `blockers` is a list of `{"code", "text",
    "spec_id", "next_step"}`. A next step suggests a review or authorized operation; it does not perform or authorize
    the act. It changes nothing. The query gives the values that the gate reads: G-01 needs `credit_request_id`
    and `fee_type`; G-02 takes `credit_request_id`; G-03 takes `decision`; G-04 needs `decision_id`; G-05 takes
    `consummation_date` (default today); G-06 needs `disbursement_id` (the releaser is the user of the call); G-07
    needs `loan_id`. 404 for an unknown application or gate. 400 `bad_request` for a missing or bad value."""
    application_id = call.path["application_id"]
    gate_id = call.path["gate_id"]
    require_application(call, application_id)
    if gate_id not in CONTEXT:
        raise NotFound(f"there is no gate {gate_id}")
    required, optional = CONTEXT[gate_id]
    missing = {key: "this value is required" for key in required if not call.query.get(key)}
    if missing:
        raise BadRequest(f"the gate {gate_id} needs more values in the query", missing)
    context: dict[str, object] = {key: call.query[key] for key in (*required, *optional) if call.query.get(key)}
    if "consummation_date" in context:
        try:
            context["consummation_date"] = date.fromisoformat(str(context["consummation_date"]))
        except ValueError:
            raise BadRequest("consummation_date is not a date", {"consummation_date": "use YYYY-MM-DD"}) from None
    if gate_id == "G-06":
        context["released_by"] = call.user["user_id"]
    result = check(call.rt, gate_id, application_id, **context)
    return {
        "application_id": application_id,
        "gate_id": gate_id,
        "passed": result.passed,
        "blockers": blocker_data(result),
    }
