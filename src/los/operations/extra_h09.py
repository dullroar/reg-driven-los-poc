"""Extra operation for the headless proof: record that a condition before an act is met.

Some deadline rows (DL-03, DL-26, DL-33, DL-34 and others) are conditions. Each one is met by a plain event, for
example `flood_determination_completed`. No other operation records such an event, so a client that has only the
API could not satisfy them. Specification Part II section 7 (the conditions) and gate G-05.
"""

from __future__ import annotations

from los.deadlines.conditions import PLAIN_EVENTS, WAIVER_EVENT
from los.operations.registry import BadRequest, Call, NotFound, operation
from los.workflow.events import record_event

# The waiver has its own control (DL-R3): the statement of the consumer. It must not go in here.
CONDITIONS = tuple(name for name in PLAIN_EVENTS if name != WAIVER_EVENT)


@operation(
    "deadlines.record_condition",
    "POST",
    "/applications/{application_id}/conditions",
    summary="Record that a condition before an act is met",
    roles=("loan_officer",),
    body={"condition": "Code", "note": "Text?", "evidence_document_id": "Id?", "deadline_id": "Int?"},
)
def record_condition(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "condition", "event_id"}`. `condition` is the name of a plain event
    that a deadline row waits for, for example `flood_determination_completed`, `settlement_provider_list_sent` or
    `lending_limit_checked`. `deadlines.list` shows the state of each condition. 404 for an unknown application.
    Supply a note or a document ID. 400 `bad_request` for missing evidence or an unknown condition."""
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    condition = call.body["condition"]
    if condition not in CONDITIONS:
        raise BadRequest(f"{condition} is not a condition event", {"condition": "one of " + ", ".join(CONDITIONS)})
    note = (call.body.get("note") or "").strip()
    document_id = call.body.get("evidence_document_id")
    if not note and not document_id:
        raise BadRequest("Supply a note or an evidence document.", {"note": "required without a document"})
    if document_id and not call.rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document_id,)).fetchone():
        raise NotFound("The evidence document does not exist.")
    deadline_id = call.body.get("deadline_id")
    if deadline_id is not None:
        if condition != "flood_insurance_in_force":
            raise BadRequest("A deadline is only supported for flood insurance evidence.")
        from los.deadlines.flood_sibling_evidence import record_insurance

        event = record_insurance(
            call.rt, application_id, deadline_id, by=call.user["user_id"], note=note, document_id=document_id
        )
        return {"ok": True, "application_id": application_id, "condition": condition, "event_id": event.event_id}
    if condition == "flood_insurance_in_force":
        from los.deadlines.flood_duties import active_duties

        if any(item.rule_id == "DL-28" for item in active_duties(call.rt, application_id)):
            raise BadRequest("Select the flood insurance deadline and record its current policy evidence.")
    event = record_event(
        call.rt,
        application_id,
        condition,
        by=call.user["user_id"],
        payload={"note": note} if note else {},
        evidence=[document_id] if document_id else [],
    )
    return {"ok": True, "application_id": application_id, "condition": condition, "event_id": event.event_id}
