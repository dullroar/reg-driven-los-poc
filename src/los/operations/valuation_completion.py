"""Record exact proof of the copies that completed a valuation duty."""

from datetime import datetime, time
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import VALUATION_COMPLETIONS
from los.deadlines.valuation_evidence import completion_proof
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.workflow.events import events_of, record_event, register_event_type

COMPLETED = "valuation_copies_delivered"
register_event_type(COMPLETED, "The required valuation versions were delivered to eligible applicants")


@operation(
    "valuations.record_completion",
    "POST",
    "/applications/{application_id}/deadlines/{deadline_id}/valuation-completion",
    summary="Record the copies that completed a valuation duty",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"copy_event_ids": "List", "electronic_consent_evidence": "Text?"},
)
def record_completion(call: Call) -> dict:
    """Record the already documented copies for one legal duty, not a new delivery.

    The list must cover all required versions and eligible recipients and may not include unrelated events.
    Electronic delivery also requires documented consent. Result: `ok`, `event_id` and `completed_on`.
    404 for a missing or out-of-file duty; 422 when the named records do not prove completion.
    """
    application_id = call.path["application_id"]
    try:
        deadline_id = int(call.path["deadline_id"])
    except (TypeError, ValueError) as error:
        raise NotFound("There is no such valuation duty.") from error
    raw_ids = call.body["copy_event_ids"]
    if not raw_ids or any(type(item) is not int or item < 1 for item in raw_ids) or len(set(raw_ids)) != len(raw_ids):
        raise FactError("Select distinct valuation delivery records.", field="copy_event_ids")
    consent = (call.body.get("electronic_consent_evidence") or "").strip()
    with transaction(call.rt.conn):
        row = call.rt.conn.execute(
            "SELECT deadline_rule_id, subject_id, status, trigger_event_id FROM deadline"
            " WHERE deadline_id = ? AND application_id = ? AND class = 'M'",
            (deadline_id, application_id),
        ).fetchone()
        if row is None or row["deadline_rule_id"] not in VALUATION_COMPLETIONS:
            raise NotFound("There is no such valuation duty on the application.")
        if row["status"] not in ("open", "met", "missed"):
            raise FactError("This valuation duty does not accept delivery evidence.")
        rule_id = row["deadline_rule_id"]
        version_id = row["trigger_event_id"] if rule_id == "DL-16" else None
        proof = completion_proof(
            call.rt,
            application_id,
            rule_id,
            version_id=version_id,
            copy_event_ids=tuple(raw_ids),
            electronic_consent=bool(consent),
        )
        if proof is None:
            raise FactError("The records must prove delivery of every required valuation copy.", field="copy_event_ids")
        payload = {
            "deadline_id": deadline_id,
            "deadline_rule_id": rule_id,
            "trigger_event_id": row["trigger_event_id"],
            "subject_id": row["subject_id"],
            "copy_event_ids": sorted(raw_ids),
            "completed_on": proof.completed_on.isoformat(),
            "electronic_consent_evidence": consent or None,
        }
        event = next((e for e in events_of(call.rt, application_id, COMPLETED) if e.payload == payload), None)
        if event is None:
            event = record_event(
                call.rt,
                application_id,
                COMPLETED,
                by=call.user["user_id"],
                occurred_at=datetime.combine(proof.completed_on, time.min, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
                payload=payload,
            )
    return {"ok": True, "event_id": event.event_id, "completed_on": proof.completed_on.isoformat()}
