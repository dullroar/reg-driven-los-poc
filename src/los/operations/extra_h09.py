"""Extra operation for the headless proof: record that a condition before an act is met.

Some deadline rows (DL-03, DL-26, DL-33, DL-34 and others) are conditions. Each one is met by a plain event, for
example `flood_determination_completed`. No other operation records such an event, so a client that has only the
API could not satisfy them. Specification Part II section 7 (the conditions) and gate G-05.
"""

from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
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
    body={
        "condition": "Code",
        "note": "Text?",
        "evidence_document_id": "Id?",
        "deadline_id": "Int?",
        "provider_list": "Object?",
    },
)
def record_condition(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "condition", "event_id"}`. `condition` is the name of a plain event
    that a deadline row waits for, for example `flood_determination_completed`, `settlement_provider_list_sent` or
    `lending_limit_checked`. `deadlines.list` shows the state of each condition. 404 for an unknown application.
    Supply a note or a document ID for other conditions. For the provider list, supply `provider_list` with
    `credit_request_id`, `providers` (a list of objects with `service`, `name`, and `contact`),
    `consumer_may_choose_other` true, `act` (`delivered` or `mailed`), `delivered_on` and optional
    `received_on` and `receipt_evidence`. Receipt needs its own evidence. Dates use YYYY-MM-DD.
    400 `bad_request` for missing evidence or an unknown condition."""
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    condition = call.body["condition"]
    if condition not in CONDITIONS:
        raise BadRequest(f"{condition} is not a condition event", {"condition": "one of " + ", ".join(CONDITIONS)})
    if condition == "settlement_provider_list_sent":
        proof = call.body.get("provider_list")
        if not isinstance(proof, dict) or set(proof) - {
            "providers",
            "act",
            "delivered_on",
            "received_on",
            "receipt_evidence",
            "consumer_may_choose_other",
            "credit_request_id",
        }:
            raise BadRequest("Supply the provider list and dated delivery evidence.")
        request_id = proof.get("credit_request_id")
        if (
            not isinstance(request_id, str)
            or not call.rt.conn.execute(
                "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request_id, application_id)
            ).fetchone()
        ):
            raise BadRequest("Select a credit request on this application.")
        providers = proof.get("providers")
        if (
            not isinstance(providers, list)
            or not providers
            or any(
                not isinstance(p, dict)
                or set(p) != {"service", "name", "contact"}
                or any(not isinstance(p[k], str) or not p[k].strip() for k in ("service", "name", "contact"))
                for p in providers
            )
            or proof.get("consumer_may_choose_other") is not True
        ):
            raise BadRequest("Supply each service, provider and contact, and the choice statement.")
        if proof.get("act") not in ("delivered", "mailed"):
            raise BadRequest("Select delivered or mailed.")
        try:
            sent = date.fromisoformat(proof.get("delivered_on", ""))
            received = date.fromisoformat(proof["received_on"]) if proof.get("received_on") else None
        except (TypeError, ValueError):
            raise BadRequest("Supply valid dates for the provider list.") from None
        today = call.rt.clock.now().astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if sent > today or (received and (received < sent or received > today)):
            raise BadRequest("The list dates are inconsistent.")
        receipt_evidence = proof.get("receipt_evidence")
        if receipt_evidence is not None and (not isinstance(receipt_evidence, str) or not receipt_evidence.strip()):
            raise BadRequest("Supply receipt evidence as text.")
        if received and not receipt_evidence:
            raise BadRequest("Supply evidence of receipt.")
        if receipt_evidence and not received:
            raise BadRequest("Supply the date of the evidenced receipt.")
        event = record_event(
            call.rt,
            application_id,
            condition,
            by=call.user["user_id"],
            occurred_at=call.rt.clock.now()
            if sent == today
            else datetime.combine(sent, time.max, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
            payload={
                "providers": providers,
                "credit_request_id": request_id,
                "consumer_may_choose_other": True,
                "act": proof["act"],
                "delivered_on": sent.isoformat(),
                "received_on": received.isoformat() if received else None,
                "receipt_evidence": proof.get("receipt_evidence"),
            },
        )
        return {"ok": True, "application_id": application_id, "condition": condition, "event_id": event.event_id}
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
