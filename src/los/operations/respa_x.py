"""Scratch documentary X acts; never sends a document."""

from datetime import datetime

from los.db.connection import transaction
from los.deadlines.respa_x_timing import local_day
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.rules.determinations import current
from los.rules.respa_transaction import iso_date
from los.workflow.events import events_of, record_event, register_event_type

OPENED = "respa_x_documentary_occurrence"
PROVIDED = "respa_x_documentary_provision"
register_event_type(OPENED, "Documented request-scoped Regulation X disclosure occurrence.")
register_event_type(PROVIDED, "Documented prior Regulation X disclosure provision.")


def scope(call):
    app, request = call.path["application_id"], call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row[0] != app:
        raise NotFound("No matching credit request.")
    return app, request


def document(call, key):
    item = call.body[key]
    if not call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (item,)).fetchone():
        raise FactError("A recorded document is required.", field=key)
    return item


def timestamp(call, key):
    try:
        raw = call.body[key]
        value = raw if isinstance(raw, datetime) else datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        raise FactError("A valid timestamp is required.", field=key) from None
    if value.tzinfo is None or value > call.rt.clock.now():
        raise FactError("Give an actual past timestamp with an offset.", field=key)
    return value


def primary(rt, app, party):
    borrowers = {}
    rows = rt.conn.execute("SELECT id, party_id FROM application_party WHERE application_id=?", (app,))
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        liability = rt.store.get("application_party", row["id"], "liability")
        if role and role.value in ("applicant", "co_applicant", "borrower", "co_borrower"):
            borrowers[row["party_id"]] = bool(liability and liability.value == "primary")
    return borrowers == {party: True}


@operation(
    "respa_x.record_occurrence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-x/occurrences",
    summary="Record a documentary X occurrence",
    roles=("loan_officer", "compliance"),
    body={
        "rule": "Text",
        "trigger_kind": "Text",
        "trigger_at": "Timestamp",
        "trigger_document_id": "Id",
        "route_document_id": "Id",
        "calendar_document_id": "Id",
        "office_open_dates": "List",
        "calendar_through": "Date",
        "recipient_party_id": "Id",
        "route_basis": "Text?",
        "purchase_basis": "Text?",
        "settlement_all_attend": "Bool?",
        "received_by": "Text?",
        "collateral_link_id": "Id?",
        "settlement_transaction": "Text?",
        "settlement_lender_is_agent": "Bool?",
        "settlement_meeting_held": "Bool?",
        "settlement_waiver": "Bool?",
    },
)
def record_occurrence(call: Call) -> dict:
    app, request = scope(call)
    rule, kind = call.body["rule"], call.body["trigger_kind"]
    if (rule, kind) not in (
        ("DL-36", "written_application"),
        ("DL-37", "application"),
        ("DL-37", "sufficient_information"),
        ("DL-38", "settlement"),
    ):
        raise FactError("This trigger type is not modeled by the manual path.")
    when = timestamp(call, "trigger_at")
    receiver = call.body.get("received_by")
    if rule == "DL-36" and receiver not in ("lender", "mortgage_broker"):
        raise FactError("Identify the lender or mortgage broker that received the written application.")
    if rule == "DL-37" and receiver not in ("lender", "mortgage_broker", "dealer"):
        raise FactError("Identify the lender, broker or dealer that received the information.")
    if rule == "DL-38" and receiver != "settlement_agent":
        raise FactError("Identify the settlement agent.")
    lien = None
    if rule == "DL-36":
        link = call.body.get("collateral_link_id")
        if (
            not link
            or not call.rt.conn.execute(
                "SELECT 1 FROM collateral_link WHERE id=? AND credit_request_id=?", (link, request)
            ).fetchone()
        ):
            raise FactError("Identify the exact linked purchase collateral.")
        lien = call.rt.store.get("collateral_link", link, "lien_position")
    if not primary(call.rt, app, call.body["recipient_party_id"]):
        raise FactError("The recipient must be a primary applicant.")
    dates = [iso_date(item) for item in call.body["office_open_dates"]]
    through = iso_date(str(call.body["calendar_through"]))
    if (
        not through
        or any(item is None or not local_day(when) < item <= through for item in dates)
        or len(set(dates)) != len(dates)
    ):
        raise FactError("Supply distinct office-open days within the calendar interval.")
    docs = [document(call, k) for k in ("trigger_document_id", "route_document_id", "calendar_document_id")]
    route_basis = call.body.get("route_basis")
    if route_basis not in (None, "corporation_consumer_nontrust"):
        raise FactError("This non-integrated route is not modeled.")
    versions = {
        rule: (row.determination_id if (row := current(call.rt.conn, rule, request)) else None)
        for rule in ("AR-01", "AR-03", "AR-20")
    }
    payload = {
        **call.body,
        "credit_request_id": request,
        "trigger_at": when.isoformat(),
        "calendar_through": through.isoformat(),
        "determination_ids": versions,
        "lien_fact_id": lien.fact_id if lien else None,
    }
    with transaction(call.rt.conn):
        event = next(
            (
                item
                for item in events_of(call.rt, app, OPENED)
                if item.occurred_at == when and item.payload == payload and item.evidence_document_ids == tuple(docs)
            ),
            None,
        )
        if event is None and any(
            item.payload.get("credit_request_id") == request and item.payload.get("rule") == rule
            for item in events_of(call.rt, app, OPENED)
        ):
            raise FactError("An earlier or conflicting occurrence needs review.")
        if event is None:
            event = record_event(
                call.rt, app, OPENED, by=call.user["user_id"], occurred_at=when, payload=payload, evidence=docs
            )
    return {"event_id": event.event_id}


@operation(
    "respa_x.record_provision",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-x/provisions",
    summary="Record evidence of a prior X provision",
    roles=("loan_officer", "compliance"),
    body={
        "trigger_event_id": "Int",
        "recipient_party_id": "Id",
        "provided_at": "Timestamp",
        "document_id": "Id",
        "provision_document_id": "Id",
        "source_kind": "Text",
        "delivery_method": "Text",
        "official_source_url": "Text?",
        "content_version": "Text?",
    },
)
def record_provision(call: Call) -> dict:
    app, request = scope(call)
    when = timestamp(call, "provided_at")
    trigger = next(
        (
            e
            for e in events_of(call.rt, app, OPENED)
            if e.event_id == call.body["trigger_event_id"] and e.payload["credit_request_id"] == request
        ),
        None,
    )
    if not trigger or (when < trigger.occurred_at and trigger.payload["rule"] != "DL-38"):
        raise FactError("Select the exact prior request occurrence.")
    if call.body["recipient_party_id"] != trigger.payload["recipient_party_id"] or not primary(
        call.rt, app, call.body["recipient_party_id"]
    ):
        raise FactError("The recipient must match the occurrence.")
    if call.body["source_kind"] not in ("simulation", "official_document") or call.body["delivery_method"] not in (
        "in_person",
        "us_mail",
    ):
        raise FactError("Choose a supported source and delivery method.")
    if call.body["source_kind"] == "official_document":
        sources = {
            "DL-36": "https://files.consumerfinance.gov/f/201503_cfpb_your-home-loan-toolkit-web.pdf",
            "DL-37": "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/",
            "DL-38": "https://www.consumerfinance.gov/rules-policy/regulations/1024/a/",
        }
        if (
            call.body.get("official_source_url") != sources[trigger.payload["rule"]]
            or not isinstance(call.body.get("content_version"), str)
            or not call.body["content_version"].strip()
        ):
            raise FactError("Record the official form source and its content version.")
    docs = [document(call, "document_id"), document(call, "provision_document_id")]
    if docs[0] == docs[1]:
        raise FactError("Provision and content need separate evidence.")
    payload = {**call.body, "credit_request_id": request, "provided_at": when.isoformat()}
    with transaction(call.rt.conn):
        event = next(
            (
                item
                for item in events_of(call.rt, app, PROVIDED)
                if item.occurred_at == when and item.payload == payload and item.evidence_document_ids == tuple(docs)
            ),
            None,
        )
        if event is None:
            event = record_event(
                call.rt, app, PROVIDED, by=call.user["user_id"], occurred_at=when, payload=payload, evidence=docs
            )
    return {"event_id": event.event_id}


@operation(
    "respa_x.occurrence",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-x/occurrences/{event_id}",
    summary="Read documentary X evidence status",
    roles=("loan_officer", "compliance", "examiner"),
)
def read_occurrence(call: Call) -> dict:
    app, request = scope(call)
    raw_id = call.path["event_id"]
    if not isinstance(raw_id, str) or not raw_id.isascii() or not raw_id.isdecimal():
        raise NotFound("No matching occurrence.")
    digits = raw_id.lstrip("0")
    if not digits or len(digits) > 19 or int(digits) > 2**63 - 1:
        raise NotFound("No matching occurrence.")
    event_id = int(digits)
    trigger = next(
        (
            e
            for e in events_of(call.rt, app, OPENED)
            if e.event_id == event_id and e.payload["credit_request_id"] == request
        ),
        None,
    )
    if trigger is None:
        raise NotFound("No matching occurrence.")
    from los.deadlines.respa_x_projection import evaluate

    result = evaluate(call.rt, app, request, trigger)
    return {
        "event_id": event_id,
        "status": result.status,
        "due_at": result.due,
        "evidence_event_id": result.evidence_id,
    }
