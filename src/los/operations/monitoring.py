"""Monitoring operations: restricted data kept apart from the credit decision (Part II section 3.8, MI-1, MI-2).

The three operations that touch values name no role in `@operation`. They give the roles of the user to the store.
The store refuses a role other than compliance and writes the access log first (MI-2). A role check here would stop
the call before the log.
"""

from __future__ import annotations

from los import monitoring
from los.operations.applications import decode_values
from los.operations.registry import BadRequest, Call, NotFound, operation


def _application(call: Call) -> str:
    application_id = call.path["application_id"]
    # read model
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")
    return application_id


def _party(call: Call, application_id: str, party_id: str) -> str:
    # read model
    found = call.rt.conn.execute(
        "SELECT 1 FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
    ).fetchone()
    if found is None:
        raise NotFound(f"the party {party_id} is not on the application {application_id}")
    return party_id


@operation(
    "monitoring.should_request",
    "GET",
    "/applications/{application_id}/monitoring/request",
    summary="Say whether the lender must ask for monitoring information",
)
def should_request(call: Call) -> dict:
    """Result: `{"requested": bool, "basis": text}`. `basis` names the rules (AR-07, AR-08) or says
    `not yet decided`. It holds no restricted value. 404 for an unknown application."""
    result = monitoring.should_request(call.rt, _application(call))
    return {"requested": result.requested, "basis": result.basis}


@operation(
    "monitoring.get",
    "GET",
    "/applications/{application_id}/monitoring",
    summary="Read the monitoring information of one party (compliance only)",
)
def get_monitoring(call: Call) -> dict:
    """Query: `party_id`. Result: `{"party_id", "values": {attribute: value}}`. The store decides: a user without
    the role compliance gets 403 `restricted` with no value, and the attempt is on the access log. 400 without
    `party_id`. 404 for an unknown application."""
    application_id = _application(call)
    party_id = call.query.get("party_id", "")
    if not party_id:
        monitoring.log_refused_read(
            call.rt,
            application_id=application_id,
            by=call.user["user_id"],
            user_roles=call.user["roles"],
            reason="Missing party ID.",
        )
        raise BadRequest("send the query party_id", {"party_id": "required"})
    values = monitoring.read(call.rt, application_id, party_id, by=call.user["user_id"], user_roles=call.user["roles"])
    return {"party_id": party_id, "values": values}


@operation(
    "monitoring.record",
    "POST",
    "/applications/{application_id}/monitoring",
    summary="Record the monitoring information of one party",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"party_id": "Id", "values": "Object"},
)
def record_monitoring(call: Call) -> dict:
    """Result: `{"ok": true, "party_id", "attributes": [name]}`. The values are not sent back. `values` has the
    attributes of `monitoring_information` as text. 403 `control` when no rule requests the information (the
    refusal is on the access log). 404 for an unknown application or a party that is not on it. 422 `invalid_fact`
    for a value that the catalog refuses."""
    application_id = _application(call)
    party_id = _party(call, application_id, call.body["party_id"])
    if not call.body["values"]:
        raise BadRequest("give one or more answers", {"values": "required"})
    values = decode_values(call, monitoring.ENTITY, call.body["values"])
    stored = monitoring.record(
        call.rt, application_id, party_id, values, by=call.user["user_id"], user_roles=call.user["roles"]
    )
    return {"ok": True, "party_id": party_id, "attributes": sorted(stored)}


@operation(
    "monitoring.access_log",
    "GET",
    "/applications/{application_id}/monitoring/access-log",
    summary="Read the access log of the monitoring information of an application",
    roles=("compliance", "examiner"),
)
def access_log(call: Call) -> dict:
    """Result: `{"items": [{"log_id", "at", "user_id", "roles", "action", "entity", "application_id", "party_id",
    "allowed", "reason"}]}`, oldest first. Each read and each refused attempt is a row. No restricted value."""
    return {"items": monitoring.access_log_of(call.rt, _application(call))}
