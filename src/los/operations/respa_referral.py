"""Scratch draft: staff attestation of a referral and already-performed paper delivery."""

import hashlib
import re
from datetime import datetime

from los.db.connection import transaction
from los.errors import FactError
from los.notices.render import render
from los.operations.registry import Call, NotFound, operation
from los.spec import implements
from los.workflow.events import events_of, record_event, register_event_type

register_event_type("respa_referral_compensation_attested", "Staff recorded documented referral compensation.")
register_event_type("respa_referral_attested", "A staff member recorded a settlement-provider referral.")
register_event_type(
    "respa_referral_delivery_attested", "A staff member recorded an already-performed disclosure delivery."
)


def _instant(value, now):
    try:
        out = value if isinstance(value, datetime) else datetime.fromisoformat(value)
        if out.tzinfo is None or out.utcoffset() is None or out > now:
            raise ValueError
        return out
    except (TypeError, ValueError):
        raise FactError("A past or current time with an offset is required.") from None


def _document(rt, doc):
    if rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() is None:
        raise FactError("The supporting document must exist.")


def _referral(call, event_id):
    return next(
        (
            e
            for e in events_of(call.rt, call.path["application_id"], "respa_referral_attested")
            if e.event_id == event_id
        ),
        None,
    )


@operation(
    "respa_referral.record",
    "POST",
    "/applications/{application_id}/respa-referrals",
    summary="Record a settlement provider referral",
    roles=("loan_officer", "compliance"),
    body={
        "credit_request_id": "Id",
        "recipient_party_id": "Id",
        "provider_party_id": "Id",
        "referral_at": "Timestamp",
        "source_document_id": "Id",
        "relationship_evidence": "Text",
        "required_use": "Bool",
        "referrer_type": "Text?",
    },
)
@implements("229")
def record(call: Call) -> dict:
    rt, app, b = call.rt, call.path["application_id"], call.body
    with transaction(rt.conn):
        if b.get("referrer_type") is not None and b["referrer_type"] not in ("lender", "other", "attorney"):
            raise FactError("Identify the documented kind of referral party.")
        row = rt.conn.execute(
            "SELECT application_id FROM credit_request WHERE id=?", (b["credit_request_id"],)
        ).fetchone()
        if not row or row["application_id"] != app:
            raise NotFound("No credit request on this application.")
        recipient = rt.conn.execute(
            "SELECT 1 FROM application_party WHERE application_id=? AND party_id=?", (app, b["recipient_party_id"])
        ).fetchone()
        provider = rt.conn.execute("SELECT 1 FROM party WHERE id=?", (b["provider_party_id"],)).fetchone()
        if not recipient or not provider or not b["relationship_evidence"].strip():
            raise FactError("Identify the referred person, provider, and relationship evidence.")
        _document(rt, b["source_document_id"])
        at = _instant(b["referral_at"], rt.clock.now())
        payload = {k: v for k, v in b.items() if k not in ("referral_at", "source_document_id")}
        prior = next(
            (
                e
                for e in events_of(rt, app, "respa_referral_attested")
                if e.occurred_at == at
                and e.payload == payload
                and e.evidence_document_ids == (b["source_document_id"],)
            ),
            None,
        )
        if prior is not None:
            return {"referral_event_id": prior.event_id}
        event = record_event(
            rt,
            app,
            "respa_referral_attested",
            by=call.user["user_id"],
            occurred_at=at,
            payload=payload,
            evidence=[b["source_document_id"]],
        )
    return {"referral_event_id": event.event_id}


@operation(
    "respa_referral.record_delivery",
    "POST",
    "/applications/{application_id}/respa-referrals/delivery",
    summary="Record a delivered referral disclosure",
    roles=("loan_officer", "compliance"),
    body={
        "referral_event_id": "Int",
        "document_id": "Id",
        "delivered_at": "Timestamp",
        "relationship_disclosed": "Bool",
        "charge_estimate_disclosed": "Bool",
        "separate_paper": "Bool",
        "delivery_evidence_document_id": "Id?",
        "delivery_method": "Text?",
        "actual_content": "Text?",
        "relationship_text": "Text?",
        "charge_min": "Text?",
        "charge_max": "Text?",
    },
)
@implements("N-18", "DL-39", "229")
def delivery(call: Call) -> dict:
    rt, app, b = call.rt, call.path["application_id"], call.body
    with transaction(rt.conn):
        source = _referral(call, b["referral_event_id"])
        if source is None:
            raise NotFound("No referral on this application.")
        _document(rt, b["document_id"])
        at = _instant(b["delivered_at"], rt.clock.now())
        extra = {}
        if b.get("actual_content") is not None:
            _document(rt, b.get("delivery_evidence_document_id"))
            if b["document_id"] == b["delivery_evidence_document_id"]:
                raise FactError("Use separate documents for the disclosure and evidence of delivery.")
            content, relationship = b["actual_content"], b.get("relationship_text")
            low, high = b.get("charge_min"), b.get("charge_max")
            provider = rt.store.get("party", source.payload["provider_party_id"], "legal_name")
            money = r"[0-9]{1,15}\.[0-9]{2}"
            if (
                provider is None
                or not isinstance(provider.value, str)
                or not provider.value.strip()
                or provider.value not in content
                or not isinstance(relationship, str)
                or not relationship.strip()
                or relationship not in content
                or relationship != source.payload.get("relationship_evidence")
                or not isinstance(low, str)
                or not isinstance(high, str)
                or not re.fullmatch(money, low)
                or not re.fullmatch(money, high)
                or int(low.replace(".", "")) > int(high.replace(".", ""))
                or low not in content
                or high not in content
                or b.get("delivery_method") not in ("in_person", "us_mail")
                or "This is not the official form." in content
            ):
                raise FactError("Record matching reviewed content, charge range, and delivery evidence.")
            extra = {
                "actual_content": content,
                "provider_name": provider.value,
                "provider_name_fact_id": provider.fact_id,
                "content_sha256": hashlib.sha256(content.encode()).hexdigest(),
                "relationship_text": relationship,
                "charge_min": low,
                "charge_max": high,
                "delivery_method": b["delivery_method"],
                "delivery_evidence_document_id": b["delivery_evidence_document_id"],
                "disclosure_document_id": b["document_id"],
            }
        payload = {
            "referral_event_id": source.event_id,
            **source.payload,
            "relationship_disclosed": b["relationship_disclosed"],
            "charge_estimate_disclosed": b["charge_estimate_disclosed"],
            "separate_paper": b["separate_paper"],
            **extra,
        }
        prior = next(
            (
                e
                for e in events_of(rt, app, "respa_referral_delivery_attested")
                if e.occurred_at == at
                and e.payload == payload
                and e.evidence_document_ids
                == tuple(dict.fromkeys([b["document_id"], *([b["delivery_evidence_document_id"]] if extra else [])]))
            ),
            None,
        )
        if prior is not None:
            return {"delivery_event_id": prior.event_id}
        event = record_event(
            rt,
            app,
            "respa_referral_delivery_attested",
            by=call.user["user_id"],
            occurred_at=at,
            payload=payload,
            evidence=list(dict.fromkeys([b["document_id"], *([b["delivery_evidence_document_id"]] if extra else [])])),
        )
    return {"delivery_event_id": event.event_id}


@operation(
    "respa_referral.record_compensation",
    "POST",
    "/applications/{application_id}/respa-referrals/compensation",
    summary="Record referral compensation evidence",
    roles=("loan_officer", "compliance"),
    body={
        "referral_event_id": "Int",
        "credit_request_id": "Id",
        "provider_party_id": "Id",
        "amount": "Text",
        "source_document_id": "Id",
    },
)
def compensation(call: Call) -> dict:
    """Record a sourced amount; this does not classify a kickback or determine legality."""
    rt, app, b = call.rt, call.path["application_id"], call.body
    with transaction(rt.conn):
        referral = _referral(call, b["referral_event_id"])
        if referral is None:
            raise NotFound("No referral on this application.")
        if any(b[k] != referral.payload.get(k) for k in ("credit_request_id", "provider_party_id")):
            raise FactError("Compensation must name the referral's credit request and provider.")
        if not re.fullmatch(r"[0-9]{1,15}\.[0-9]{2}", b["amount"]):
            raise FactError("The compensation must be a nonnegative amount in dollars and cents.")
        _document(rt, b["source_document_id"])
        if b["source_document_id"] in referral.evidence_document_ids:
            raise FactError("Use the separate compensation source document.")
        payload = {
            "referral_event_id": referral.event_id,
            "credit_request_id": b["credit_request_id"],
            "provider_party_id": b["provider_party_id"],
            "amount": b["amount"],
        }
        existing = next(
            (
                e
                for e in events_of(rt, app, "respa_referral_compensation_attested")
                if e.payload == payload and e.evidence_document_ids == (b["source_document_id"],)
            ),
            None,
        )
        if existing:
            return {"compensation_event_id": existing.event_id}
        event = record_event(
            rt,
            app,
            "respa_referral_compensation_attested",
            by=call.user["user_id"],
            payload=payload,
            evidence=[b["source_document_id"]],
        )
        return {"compensation_event_id": event.event_id}


@operation(
    "respa_referral.list",
    "GET",
    "/applications/{application_id}/respa-referrals",
    summary="Inspect referral evidence",
    roles=("loan_officer", "customer_service_rep", "underwriter", "approver", "closer", "compliance", "examiner"),
)
def list_referrals(call: Call) -> dict:
    app = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id=?", (app,)).fetchone() is None:
        raise NotFound("No application.")
    deliveries = events_of(call.rt, app, "respa_referral_delivery_attested")
    compensation_events = events_of(call.rt, app, "respa_referral_compensation_attested")
    rows = {
        item["trigger_event_id"]: item
        for item in call.rt.conn.execute(
            "SELECT trigger_event_id, status, note, satisfied_by_event_id FROM deadline "
            "WHERE application_id=? AND deadline_rule_id='DL-39' AND class='M'",
            (app,),
        )
    }
    return {
        "items": [
            {
                "referral_event_id": event.event_id,
                "credit_request_id": event.payload["credit_request_id"],
                "status": rows[event.event_id]["status"]
                if event.event_id in rows and rows[event.event_id]["status"] != "open"
                else "review",
                "status_note": rows[event.event_id]["note"] if event.event_id in rows else "",
                "satisfied_by_event_id": rows[event.event_id]["satisfied_by_event_id"]
                if event.event_id in rows
                else None,
                "compensation": [
                    {
                        "event_id": c.event_id,
                        "amount": c.payload["amount"],
                        "recorded_by": c.recorded_by,
                        "source_document_id": c.evidence_document_ids[0],
                        "recorded_at": c.recorded_at.isoformat(),
                    }
                    for c in compensation_events
                    if c.payload.get("referral_event_id") == event.event_id
                    and c.payload.get("credit_request_id") == event.payload.get("credit_request_id")
                    and c.payload.get("provider_party_id") == event.payload.get("provider_party_id")
                    and len(c.evidence_document_ids) == 1
                ],
                "compensation_assessment": "not_classified",
                "delivery_event_ids": [
                    e.event_id for e in deliveries if e.payload.get("referral_event_id") == event.event_id
                ],
            }
            for event in events_of(call.rt, app, "respa_referral_attested")
        ]
    }


@operation(
    "respa_referral.preview",
    "GET",
    "/applications/{application_id}/respa-referrals/{referral_event_id}/summary",
    summary="Preview a fictional affiliated business disclosure",
    roles=("loan_officer", "compliance", "examiner"),
)
@implements("N-18")
def preview(call: Call) -> dict:
    identifier = call.path["referral_event_id"]
    if not identifier.isascii() or not identifier.isdigit() or len(identifier) > 18:
        raise NotFound("No referral on this application.")
    if _referral(call, int(identifier)) is None:
        raise NotFound("No referral on this application.")
    return {"notice_id": "N-18", "mode": "simulation", "content": render("N-18", {}).text}
