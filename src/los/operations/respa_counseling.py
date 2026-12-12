"""Record Regulation X counseling information and evidence of prior provision."""

from los.db.connection import transaction
from los.deadlines import respa_counseling
from los.errors import FactError
from los.notices.render import render
from los.operations.registry import Call, NotFound, operation
from los.rules.respa_transaction import iso_date
from los.spec import implements
from los.workflow.events import events_of, record_event


def _scope(call):
    app, request = call.path["application_id"], call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row[0] != app:
        raise NotFound("There is no such credit request on this application.")
    return app, request


def _document(call, key):
    value = call.body[key]
    if call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (value,)).fetchone() is None:
        raise FactError("The source must be a recorded document.", field=key)
    return value


def _time(call, key):
    value = respa_counseling.instant(call.body[key])
    if value is None or value > call.rt.clock.now():
        raise FactError("Supply an actual current or past time with an offset.", field=key)
    return value


def _record(call, app, kind, when, payload, docs):
    with transaction(call.rt.conn):
        match = next(
            (
                event
                for event in events_of(call.rt, app, kind)
                if event.occurred_at == when and event.payload == payload and event.evidence_document_ids == tuple(docs)
            ),
            None,
        )
        if match is None:
            match = record_event(
                call.rt,
                app,
                kind,
                by=call.user["user_id"],
                occurred_at=when,
                payload=payload,
                evidence=docs,
            )
    return {"event_id": match.event_id}


@operation(
    "respa.record_counseling_trigger",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-triggers",
    summary="Record the application information received for RESPA counseling",
    roles=("loan_officer", "compliance"),
    body={
        "trigger_kind": "Text",
        "received_at": "Timestamp",
        "received_by": "Text",
        "evidence_document_id": "Id",
        "calendar_document_id": "Id?",
        "calendar_through": "Date?",
        "office_open_dates": "List?",
    },
)
@implements("DL-35", "227")
def record_trigger(call: Call) -> dict:
    """Request-level staff attestation of a dated Regulation X receipt, not the Regulation Z threshold."""
    app, request = _scope(call)
    when = _time(call, "received_at")
    if call.body["trigger_kind"] not in ("application", "sufficient_information"):
        raise FactError(
            "Specify whether the lender, dealer or broker received the application or sufficient information."
        )
    if call.body["received_by"] not in ("lender", "mortgage_broker", "dealer"):
        raise FactError("Identify whether the lender, mortgage broker or dealer received the information.")
    docs = [_document(call, "evidence_document_id")]
    payload = {
        "credit_request_id": request,
        "trigger_kind": call.body["trigger_kind"],
        "received_by": call.body["received_by"],
        "evidence_document_id": docs[0],
    }
    calendar_keys = ("calendar_document_id", "calendar_through", "office_open_dates")
    if any(key in call.body for key in calendar_keys):
        if any(key not in call.body for key in calendar_keys):
            raise FactError("Give the calendar document, its last date and the complete office-open days.")
        through = iso_date(str(call.body["calendar_through"]))
        dates = [iso_date(day) for day in call.body["office_open_dates"]]
        if (
            not through
            or any(day is None or not when.date() < day <= through for day in dates)
            or (len(set(dates)) != len(dates))
        ):
            raise FactError("The office-open dates must be distinct and in the stated calendar interval.")
        docs.append(_document(call, "calendar_document_id"))
        payload.update(
            calendar_document_id=docs[-1],
            calendar_through=through.isoformat(),
            office_open_dates=[day.isoformat() for day in sorted(dates)],
        )
    return _record(call, app, respa_counseling.OPENED, when, payload, docs)


@operation(
    "respa.record_counseling_provision",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-provisions",
    summary="Record documentary proof of an earlier RESPA counseling list provision",
    roles=("loan_officer", "compliance"),
    body={
        "trigger_event_id": "Int",
        "recipient_party_id": "Id",
        "provided_at": "Timestamp",
        "delivery_method": "Text",
        "list_document_id": "Id",
        "delivery_document_id": "Id",
        "source_kind": "Text",
        "source_acquired_on": "Date",
    },
)
@implements("DL-35", "N-14", "227")
def record_provision(call: Call) -> dict:
    """Record an attestation, not a delivery command or an external data lookup."""
    app, request = _scope(call)
    when = _time(call, "provided_at")
    body = call.body
    trigger = next(
        (
            ev
            for ev in events_of(call.rt, app, respa_counseling.OPENED)
            if ev.event_id == body["trigger_event_id"] and ev.payload.get("credit_request_id") == request
        ),
        None,
    )
    if trigger is None or when < trigger.occurred_at:
        raise FactError("Select the exact prior counseling occurrence for this credit request.")
    if not respa_counseling.primary_recipient(call.rt, app, body["recipient_party_id"]):
        raise FactError("The documented recipient must be an applicant with primary liability.")
    if body["source_kind"] not in (*respa_counseling.SOURCES, "simulation"):
        raise FactError("Identify the documented Bureau website or Bureau or HUD data, or select simulation.")
    if body["delivery_method"] not in ("in_person", "us_mail"):
        raise FactError("Only in-person or mailed delivery evidence is supported here.")
    acquired = iso_date(str(body["source_acquired_on"]))
    if acquired is None or not 0 <= (when.date() - acquired).days <= 30:
        raise FactError("The list source must be no more than 30 days old and not after provision.")
    docs = [_document(call, name) for name in ("list_document_id", "delivery_document_id")]
    if docs[0] == docs[1]:
        raise FactError("Keep the list and the proof of provision as separate records.")
    payload = {
        "credit_request_id": request,
        "trigger_event_id": trigger.event_id,
        "recipient_party_id": body["recipient_party_id"],
        "delivery_method": body["delivery_method"],
        "source_kind": body["source_kind"],
        "source_acquired_on": acquired.isoformat(),
        "list_document_id": docs[0],
        "delivery_document_id": docs[1],
    }
    return _record(call, app, respa_counseling.PROVIDED, when, payload, docs)


@operation(
    "respa.preview_counseling_summary",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-summary",
    summary="Read the fictional RESPA counseling summary",
    roles=("loan_officer", "compliance", "examiner"),
)
@implements("N-14", "227")
def preview_summary(call: Call) -> dict:
    """Read a fictional summary. It cannot serve as a sourced list or clear an occurrence."""
    _scope(call)
    rendered = render("N-14", {})
    return {"content": rendered.text, "mode": "simulation", "notice_id": "N-14"}


@operation(
    "respa.record_heloc_anchor",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-counseling-heloc-anchors",
    summary="Record evidence of a proposed HELOC counseling timing anchor",
    roles=("loan_officer", "compliance"),
    body={
        "counseling_trigger_event_id": "Int",
        "channel": "Text",
        "application_provided_at": "Timestamp?",
        "application_received_at": "Timestamp?",
        "election_document_id": "Id",
        "application_document_id": "Id",
        "eligibility_document_id": "Id",
    },
)
@implements("DL-35", "227")
def record_heloc_anchor(call: Call) -> dict:
    """Capture staff-attested history for review, without determining legal eligibility."""
    app, request = _scope(call)
    body = call.body
    trigger = next(
        (
            e
            for e in events_of(call.rt, app, respa_counseling.OPENED)
            if e.event_id == body["counseling_trigger_event_id"] and e.payload.get("credit_request_id") == request
        ),
        None,
    )
    if trigger is None:
        raise FactError("Select an existing counseling occurrence for this credit request.")
    channel = body["channel"]
    key = (
        "application_provided_at"
        if channel in ("direct", "electronic", "mailed_to_consumer")
        else "application_received_at"
        if channel in ("telephone", "intermediary", "publication")
        else None
    )
    if key is None or key not in body:
        raise FactError("Record the application time supported by this channel.")
    when = _time(call, key)
    docs = [_document(call, k) for k in ("election_document_id", "application_document_id", "eligibility_document_id")]
    if len(set(docs)) != len(docs):
        raise FactError("Use distinct source records for election, application and eligibility.")
    payload = {
        "credit_request_id": request,
        "counseling_trigger_event_id": trigger.event_id,
        "channel": channel,
        "anchor_kind": key,
        "election_document_id": docs[0],
        "application_document_id": docs[1],
        "eligibility_document_id": docs[2],
        "status": "review",
    }
    result = _record(call, app, respa_counseling.HELOC_ANCHOR, when, payload, docs)
    return {**result, "status": "review"}
