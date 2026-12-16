"""Record scoped servicing and content review of a flood notice."""

from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import deadlines_of
from los.deadlines.flood_duties import active_duties
from los.deadlines.flood_sibling_evidence import assess
from los.errors import FactError
from los.rules.sources import DatabaseSource
from los.services.facts import _escrow_document
from los.suite_data import read_los_policy_adoption
from los.workflow.events import events_of, record_event, register_event_type

EVENT = "flood_notice_policy_review_recorded"
register_event_type(EVENT, "Flood notice servicing and content review")
POLICIES = {
    "lender.d11.outside_servicer_notice": (
        "same day as borrower notice if known otherwise immediately on identification"
    ),
    "lender.d11.model_content_review": "applicable model and transaction-specific content; distinguish self servicing",
    "lender.d11.other_notice_comparison": "compare other similar notices",
}


def _policies(rt, day):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return "legacy"
    if source.binding_status() != "matched":
        return None
    states = []
    for key, expected in POLICIES.items():
        selected = read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
        if selected is None or selected.bundle_id != source.matched_release():
            return None
        if selected.status == "before_adoption":
            states.append("before")
        elif selected.status == "active" and selected.selected and selected.selected.value == expected:
            states.append("active")
        else:
            return None
    return states[0] if len(set(states)) == 1 else None


def _context(rt, app, duty):
    proof = assess(
        rt,
        app,
        duty.request_id,
        duty.building_id,
        "DL-27",
        epoch_id=duty.epoch_id,
        trigger_event_id=duty.trigger.event_id,
    )
    if proof.state != "met":
        return None
    receipts = [e for e in events_of(rt, app, "notice_received:N-06") if e.event_id == proof.evidence_event_id]
    if not receipts:
        assurances = [
            e for e in events_of(rt, app, "flood_seller_notice_provided") if e.event_id == proof.evidence_event_id
        ]
        if len(assurances) != 1:
            return None
        assurance = assurances[0]
        return {
            "request_id": duty.request_id,
            "building_id": duty.building_id,
            "trigger_event_id": duty.trigger.event_id,
            "seller_assurance_event_id": assurance.event_id,
            "fingerprint": proof.fingerprint,
            "notice_day": assurance.payload["notice_given_on"],
            "send_recorded_at": assurance.recorded_at.isoformat(),
        }
    if len(receipts) != 1:
        return None
    receipt = receipts[0]
    cid = receipt.payload.get("communication_id")
    sends = [
        e
        for e in events_of(rt, app, "notice_sent:N-06")
        if cid in e.payload.get("communication_ids", []) and e.payload.get("credit_request_id") == duty.request_id
    ]
    if len(sends) != 1:
        return None
    return {
        "request_id": duty.request_id,
        "building_id": duty.building_id,
        "trigger_event_id": duty.trigger.event_id,
        "receipt_event_id": receipt.event_id,
        "fingerprint": proof.fingerprint,
        "send_event_id": sends[0].event_id,
        "sent_at": sends[0].occurred_at.isoformat(),
        "send_recorded_at": sends[0].recorded_at.isoformat(),
    }


def _duty(rt, app, deadline_id):
    row = next(
        (
            r
            for r in deadlines_of(rt, app)
            if r.deadline_id == deadline_id and r.deadline_rule_id == "DL-27" and r.cls == "M"
        ),
        None,
    )
    return next(
        (
            d
            for d in active_duties(rt, app)
            if row
            and d.rule_id == "DL-27"
            and d.trigger.event_id == row.trigger_event_id
            and d.request_id == row.subject_id
        ),
        None,
    )


def record(
    rt,
    app,
    deadline_id,
    document_id,
    servicing,
    servicer,
    identified_at,
    transmitted_at,
    content_review,
    comparison_review,
    prompt_review,
    content_approved,
    comparison_complete,
    prompt_confirmed,
    *,
    by,
):
    with transaction(rt.conn):
        duty = _duty(rt, app, deadline_id)
        context = _context(rt, app, duty) if duty else None
        now = rt.clock.now()
        if context is None or _policies(rt, now.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()) != "active":
            raise FactError("The current borrower notice and dated policy need review.")
        if not all(isinstance(x, str) and x.strip() for x in (servicer, content_review, comparison_review)):
            raise FactError("Record the servicer and both content reviews.")
        if content_approved is not True or comparison_complete is not True:
            raise FactError("Confirm the model content and similar notice reviews.")
        if servicing not in {"self", "outside"}:
            raise FactError("Identify self or outside servicing.")
        if servicing == "self":
            if identified_at is not None or transmitted_at is not None or prompt_review or prompt_confirmed:
                raise FactError("Self servicing has no outside transmission.")
        else:
            if not all(
                isinstance(x, datetime) and x.tzinfo is not None and x.utcoffset() is not None
                for x in (identified_at, transmitted_at)
            ):
                raise FactError("Record the outside servicer identification and transmission times.")
            if identified_at > transmitted_at or transmitted_at > now:
                raise FactError("The outside servicer times need review.")
            zone = ZoneInfo(INSTITUTION_ZONE)
            if "sent_at" in context:
                sent = datetime.fromisoformat(context["sent_at"])
                notice_day = sent.astimezone(zone).date()
                known = identified_at <= sent
            else:
                from datetime import date

                notice_day = date.fromisoformat(context["notice_day"])
                known = identified_at.astimezone(zone).date() < notice_day
            same_day = transmitted_at.astimezone(zone).date() == notice_day
            if known and not same_day:
                raise FactError("The identified outside servicer needs same-day notice.")
            if not known and not (
                prompt_confirmed is True and isinstance(prompt_review, str) and prompt_review.strip()
            ):
                raise FactError("Document review of the outside servicer notice promptness.")
        document = _escrow_document(rt, app, document_id, now)
        payload = {
            "deadline_id": deadline_id,
            "context": context,
            "document": document,
            "servicing": servicing,
            "servicer": servicer.strip(),
            "identified_at": identified_at.isoformat() if identified_at else None,
            "transmitted_at": transmitted_at.isoformat() if transmitted_at else None,
            "content_review": content_review.strip(),
            "comparison_review": comparison_review.strip(),
            "prompt_review": prompt_review.strip() if prompt_review else "",
            "content_approved": content_approved,
            "comparison_complete": comparison_complete,
            "prompt_confirmed": prompt_confirmed,
        }
        return record_event(rt, app, EVENT, by=by, evidence=[document_id], payload=payload)


def blocked(rt, app, day):
    policies = _policies(rt, day)
    duties = [d for d in active_duties(rt, app) if d.rule_id == "DL-27"]
    if not duties or policies in {"legacy", "before"}:
        return False
    if policies != "active":
        return True
    for duty in duties:
        context = _context(rt, app, duty)
        if context is None:
            return True
        try:
            zone = ZoneInfo(INSTITUTION_ZONE)
            from datetime import date

            sent_day = (
                datetime.fromisoformat(context["sent_at"]).astimezone(zone).date()
                if "sent_at" in context
                else date.fromisoformat(context["notice_day"])
            )
            recorded = datetime.fromisoformat(context["send_recorded_at"])
            sent_policy = _policies(rt, sent_day)
            recorded_policy = _policies(rt, recorded.astimezone(zone).date())
            if sent_policy == recorded_policy == "before" and recorded <= rt.clock.now():
                continue
            if sent_policy != "active" or recorded_policy != "active":
                return True
        except (TypeError, ValueError):
            return True
        valid = False
        for event in reversed(events_of(rt, app, EVENT)):
            p = event.payload
            if p.get("context") != context:
                continue
            try:
                user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (event.recorded_by,)).fetchone()
                import json

                if (
                    p.get("content_approved") is True
                    and p.get("comparison_complete") is True
                    and p.get("servicing") in {"self", "outside"}
                    and event.recorded_at <= rt.clock.now()
                    and user
                    and "compliance" in json.loads(user["roles"])
                    and event.evidence_document_ids == (p["document"]["document_id"],)
                    and _escrow_document(rt, app, p["document"]["document_id"], event.recorded_at) == p["document"]
                ):
                    valid = True
                    break
            except (FactError, KeyError, TypeError, ValueError):
                pass
            break
        if not valid:
            return True
    return False
