"""Document a scoped, independent review of a short flood notice interval."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import deadlines_of
from los.deadlines.flood_duties import active_duties
from los.deadlines.flood_sibling_evidence import assess
from los.errors import FactError
from los.rules.sources import DatabaseSource
from los.services.facts import _escrow_document
from los.suite_data import read_los_policy_adoption, read_los_setting
from los.workflow.events import events_of, record_event, register_event_type

EVENT = "flood_notice_timing_review_recorded"
register_event_type(EVENT, "Independent review of a short flood notice interval")


def _selected(rt, day):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() != "matched":
        return None
    policy = read_los_policy_adoption(
        rt.conn, "lender.d11.shorter_review", day, unit="none", selector="event_date", value_type="text"
    )
    benchmark = read_los_setting(
        rt.conn,
        "reference.fzd.native_notice_lead_days",
        day,
        unit="day",
        selector="recorded_date",
        value_type="integer",
    )
    native = read_los_setting(
        rt.conn,
        "policy.native.flood_notice_lead_days",
        day,
        unit="day",
        selector="consummation_date",
        value_type="integer",
    )
    if (
        policy.status != "active"
        or policy.selected is None
        or policy.selected.value != "document review for shorter period"
        or benchmark is None
        or native is None
        or native.bundle_id != source.matched_release()
        or type(native.value) is not int
        or native.value <= 0
        or type(benchmark.value) is not int
        or benchmark.value <= 0
        or policy.bundle_id != source.matched_release()
        or benchmark.bundle_id != source.matched_release()
    ):
        return None
    fields = ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "value")
    return {
        "policy": {k: getattr(policy.selected, k) for k in fields},
        "benchmark": {**{k: getattr(benchmark, k) for k in fields}, "value": max(benchmark.value, native.value)},
        "native_benchmark": {k: getattr(native, k) for k in fields},
    }


def _context(rt, app, duty, closing, when):
    result = assess(
        rt,
        app,
        duty.request_id,
        duty.building_id,
        "DL-27",
        epoch_id=duty.epoch_id,
        trigger_event_id=duty.trigger.event_id,
    )
    receipts = [e for e in events_of(rt, app, "notice_received:N-06") if e.event_id == result.evidence_event_id]
    if result.state != "met" or len(receipts) != 1:
        return None
    receipt = receipts[0]
    cid = receipt.payload.get("communication_id")
    sends = [
        e
        for e in events_of(rt, app, "notice_sent:N-06")
        if e.payload.get("credit_request_id") == duty.request_id
        and e.payload.get("notice_id") == "N-06"
        and isinstance(e.payload.get("communication_ids"), list)
        and cid in e.payload["communication_ids"]
    ]
    comm = rt.conn.execute(
        "SELECT recipient_party_id FROM communication WHERE communication_id=? AND application_id=?", (cid, app)
    ).fetchone()
    if len(sends) != 1 or comm is None:
        return None
    send = sends[0]
    if not send.recorded_by or not receipt.recorded_by:
        return None
    if not (send.occurred_at <= receipt.occurred_at <= when and send.recorded_at <= receipt.recorded_at <= when):
        return None
    zone = ZoneInfo(INSTITUTION_ZONE)
    receipt_day = receipt.occurred_at.astimezone(zone).date()
    act_day = when.astimezone(zone).date()
    if receipt_day >= closing or act_day >= closing:
        return None
    receipt_policy, act_policy = _selected(rt, receipt_day), _selected(rt, act_day)
    if receipt_policy is None or act_policy is None:
        return None
    if not 0 < (closing - receipt_day).days < receipt_policy["benchmark"]["value"]:
        return None
    return {
        "request_id": duty.request_id,
        "building_id": duty.building_id,
        "epoch_id": duty.epoch_id,
        "trigger_event_id": duty.trigger.event_id,
        "receipt_event_id": receipt.event_id,
        "receipt_fingerprint": result.fingerprint,
        "communication_id": cid,
        "recipient_id": comm["recipient_party_id"],
        "receipt_at": receipt.occurred_at.isoformat(),
        "receipt_recorded_at": receipt.recorded_at.isoformat(),
        "receipt_recorded_by": receipt.recorded_by,
        "send_event_id": send.event_id,
        "sent_at": send.occurred_at.isoformat(),
        "send_recorded_at": send.recorded_at.isoformat(),
        "sent_by": send.recorded_by,
        "closing_date": closing.isoformat(),
        "receipt_policy": receipt_policy,
        "review_policy": act_policy,
    }


def record(rt, app, deadline_id, receipt_event_id, closing, document_id, reason, affirmative, *, by):
    if not isinstance(closing, date) or isinstance(closing, datetime):
        raise FactError("Select the proposed closing date.")
    if affirmative is not True or not isinstance(reason, str) or not reason.strip():
        raise FactError("Record an affirmative review and a substantive reason.")
    user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (by,)).fetchone()
    if user is None or "compliance" not in json.loads(user["roles"]):
        raise FactError("A compliance reviewer must record the notice timing review.")
    with transaction(rt.conn):
        row = next(
            (
                x
                for x in deadlines_of(rt, app)
                if x.deadline_id == deadline_id
                and x.deadline_rule_id == "DL-27"
                and x.cls == "M"
                and x.status in ("open", "met", "missed")
            ),
            None,
        )
        duty = next(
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
        if duty is None:
            raise FactError("Select a current borrower flood notice duty.")
        now = rt.clock.now()
        context = _context(rt, app, duty, closing, now)
        if context is None or type(receipt_event_id) is not int or context["receipt_event_id"] != receipt_event_id:
            raise FactError("The selected scoped receipt, date or dated timing policy needs review.")
        if by in (context["sent_by"], context["receipt_recorded_by"]):
            raise FactError("A different reviewer must review the notice timing.")
        document = _escrow_document(rt, app, document_id, now)
        link = next(
            e for e in events_of(rt, app, "application_document_recorded") if e.event_id == document["event_id"]
        )
        payload = {
            "deadline_id": deadline_id,
            "context": context,
            "document": document,
            "document_link": {"occurred_at": link.occurred_at.isoformat(), "recorded_at": link.recorded_at.isoformat()},
            "reason": reason.strip(),
            "affirmative": True,
        }
        for prior in reversed(events_of(rt, app, EVENT)):
            if (
                prior.recorded_by == by
                and prior.payload == payload
                and prior.evidence_document_ids == (document_id,)
                and valid(rt, app, duty, closing)
            ):
                return prior
        event = record_event(rt, app, EVENT, by=by, evidence=[document_id], payload=payload)
    return event


def valid(rt, app, duty, closing):
    """Recheck the exact recorded facts; this is not a legal conclusion."""
    for event in reversed(events_of(rt, app, EVENT)):
        p = event.payload
        context = p.get("context")
        if not isinstance(context, dict) or context.get("trigger_event_id") != duty.trigger.event_id:
            continue
        try:
            if (
                event.recorded_at != event.occurred_at
                or event.recorded_at > rt.clock.now()
                or p.get("affirmative") is not True
                or not isinstance(p.get("reason"), str)
                or not p["reason"].strip()
                or not event.recorded_by
                or event.recorded_by in (context.get("sent_by"), context.get("receipt_recorded_by"))
            ):
                continue
            user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (event.recorded_by,)).fetchone()
            if user is None or "compliance" not in json.loads(user["roles"]):
                continue
            row = next(
                (
                    x
                    for x in deadlines_of(rt, app)
                    if x.deadline_id == p.get("deadline_id")
                    and x.deadline_rule_id == "DL-27"
                    and x.cls == "M"
                    and x.trigger_event_id == duty.trigger.event_id
                    and x.subject_id == duty.request_id
                    and x.status in ("open", "met", "missed")
                ),
                None,
            )
            if row is None:
                continue
            document_id = p["document"]["document_id"]
            links = [
                e
                for e in events_of(rt, app, "application_document_recorded")
                if e.event_id == p["document"].get("event_id")
            ]
            if len(links) != 1 or p.get("document_link") != {
                "occurred_at": links[0].occurred_at.isoformat(),
                "recorded_at": links[0].recorded_at.isoformat(),
            }:
                continue
            if (
                event.evidence_document_ids != (document_id,)
                or type(p["document"].get("event_id")) is not int
                or p["document"]["event_id"] >= event.event_id
                or type(context.get("receipt_event_id")) is not int
                or context["receipt_event_id"] >= event.event_id
                or type(context.get("send_event_id")) is not int
                or context["send_event_id"] >= event.event_id
                or _escrow_document(rt, app, document_id, event.recorded_at) != p["document"]
            ):
                continue
            if _context(rt, app, duty, closing, event.recorded_at) == context:
                return True
        except (FactError, KeyError, TypeError, ValueError):
            continue
    return False
