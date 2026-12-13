"""Project ordinary referral evidence; legal alternatives remain review."""

import hashlib
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.respa_work import sync_task
from los.rules import determinations
from los.spec import implements
from los.workflow.events import events_of


@implements("DL-39", "229")
def sync_referrals(rt, app, now, *, recheck=False):
    triggers = events_of(rt, app, "respa_referral_attested")
    if not triggers:
        return
    deliveries = events_of(rt, app, "respa_referral_delivery_attested")
    for trigger in triggers:
        request = trigger.payload.get("credit_request_id")
        row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
        if not row or row[0] != app or trigger.occurred_at > rt.clock.now():
            continue
        existing = rt.conn.execute(
            "SELECT status FROM deadline WHERE application_id=? AND deadline_rule_id='DL-39' "
            "AND trigger_event_id=? AND class='M'",
            (app, trigger.event_id),
        ).fetchone()
        if recheck and (existing is None or existing["status"] != "open"):
            continue
        if existing is not None and existing["status"] == "met":
            continue
        outcome = determinations.current(rt.conn, "AR-20", request)
        valid = []
        for event in deliveries:
            p = event.payload
            if p.get("referral_event_id") != trigger.event_id or event.occurred_at > rt.clock.now():
                continue
            if any(
                p.get(k) != trigger.payload.get(k)
                for k in ("credit_request_id", "recipient_party_id", "provider_party_id")
            ):
                continue
            content = p.get("actual_content")
            name_fact = rt.conn.execute(
                "SELECT 1 FROM fact WHERE fact_id=? AND entity='party' AND entity_id=? AND attribute='legal_name'",
                (p.get("provider_name_fact_id"), p["provider_party_id"]),
            ).fetchone()
            if (
                not isinstance(content, str)
                or hashlib.sha256(content.encode()).hexdigest() != p.get("content_sha256")
                or not isinstance(p.get("provider_name"), str)
                or not p["provider_name"]
                or p["provider_name"] not in content
                or name_fact is None
                or any(
                    p.get(k) is not True
                    for k in ("separate_paper", "relationship_disclosed", "charge_estimate_disclosed")
                )
                or p.get("delivery_method") not in ("in_person", "us_mail")
                or any(
                    p.get(k) not in event.evidence_document_ids
                    for k in ("delivery_evidence_document_id", "disclosure_document_id")
                )
            ):
                continue
            valid.append(event)
        timely = next((event for event in valid if event.occurred_at <= trigger.occurred_at), None)
        review = False
        if outcome is not None and outcome.outcome == "exempt":
            status, proof, note = "not_applicable", None, "This credit request is outside RESPA coverage."
        elif not outcome or outcome.outcome != "covered":
            status, proof, note, review = "open", None, "RESPA coverage needs review.", True
        elif trigger.payload.get("required_use") is not False:
            status, proof, note, review = "open", None, "The applicable timing alternative needs review.", True
        elif timely:
            status, proof, note = "met", timely.event_id, "A reviewed disclosure was provided on time."
        elif trigger.payload.get("referrer_type") != "other":
            status, proof, note, review = "open", None, "Verify whether the lender GFE alternative applies.", True
        elif not recheck and rt.clock.now() > trigger.occurred_at:
            status, proof, note = "missed", None, "No timely reviewed disclosure is on file."
        else:
            status, proof, note = "open", None, "Disclosure evidence needs review."
        due = trigger.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
        if review:
            note += f" Referral date for review: {due}."
            due = None
        rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status, "
            "satisfied_by_event_id, class, note, created_at) VALUES (?, 'DL-39', ?, ?, ?, ?, ?, 'M', ?, ?) "
            "ON CONFLICT (application_id, deadline_rule_id, trigger_event_id, class) DO UPDATE SET "
            "due_at=excluded.due_at, status=excluded.status, satisfied_by_event_id=excluded.satisfied_by_event_id, "
            "note=excluded.note",
            (app, trigger.event_id, request, due, status, proof, note, now),
        )
        sync_task(rt, app, "DL-39", trigger.event_id, status, "Provide the affiliated business disclosure.")
