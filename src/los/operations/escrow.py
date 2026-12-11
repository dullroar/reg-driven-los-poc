"""Record actual establishment of a request-scoped escrow account."""

from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.calc.escrow import estimate_escrow, sourced_charge
from los.clock import INSTITUTION_ZONE
from los.errors import FactError
from los.notices.escrow_content import statement_content
from los.operations.registry import Call, NotFound, operation
from los.spec import implements
from los.workflow.events import record_event, register_event_type

ESTABLISHED = "escrow_account_established"
register_event_type(ESTABLISHED, "An escrow account was established with an aggregate analysis")


@operation(
    "escrow.establish",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/escrow-accounts",
    summary="Record an established escrow account and its analysis",
    roles=("loan_officer", "closer", "compliance"),
    body={
        "established_at": "Timestamp",
        "analysis_at": "Timestamp",
        "analysis_document_id": "Id",
        "account_document_id": "Id",
        "first_payment_date": "Date",
        "charges": "List",
        "loan_condition": "Bool",
        "mortgage_payment": "Money",
        "state_limit": "Money?",
        "document_limit": "Money?",
        "elected_cushion": "Money?",
        "payment_basis": "Text?",
        "other_monthly": "Money?",
        "payment_document_id": "Id?",
    },
)
@implements("132", "231", "DL-17")
def establish(call: Call) -> dict:
    app, request = call.path["application_id"], call.path["credit_request_id"]
    rt, body = call.rt, call.body
    row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row[0] != app:
        raise NotFound("There is no such credit request on this application.")
    when = body["established_at"]
    if when.tzinfo is None or when.utcoffset() is None or when > rt.clock.now():
        raise FactError("The account needs an actual current or past establishment time with an offset.")
    analysis_at = body["analysis_at"]
    if analysis_at.tzinfo is None or analysis_at.utcoffset() is None or analysis_at >= when:
        raise FactError("The documented analysis must precede account establishment.")
    if (
        type(body["loan_condition"]) is not bool
        or body["first_payment_date"] <= when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    ):
        raise FactError("Identify the loan condition and the first payment after establishment.")
    documents = [body["account_document_id"], body["analysis_document_id"]]
    charges = []
    try:
        for item in body["charges"]:
            documents.append(item["document_id"])
            charges.append(sourced_charge(item))
        limits = {
            key: Decimal(str(body[key]))
            for key in ("state_limit", "document_limit", "elected_cushion")
            if body.get(key) is not None
        }
        mortgage = Decimal(str(body["mortgage_payment"]))
        if not mortgage.is_finite() or mortgage <= 0:
            raise ValueError("A positive mortgage payment is required")
        estimate = estimate_escrow(body["first_payment_date"], charges, **limits)
        payment_basis = body.get("payment_basis")
        other_monthly = Decimal(str(body.get("other_monthly") or "0"))
        if not other_monthly.is_finite() or other_monthly < 0:
            raise ValueError("Other monthly charges must be nonnegative")
        if payment_basis is not None:
            if payment_basis not in ("mortgage_total", "principal_interest") or not body.get("payment_document_id"):
                raise ValueError("Name the payment basis and its source document")
            documents.append(body["payment_document_id"])
    except (KeyError, ValueError, TypeError, InvalidOperation) as exc:
        raise FactError(f"The escrow analysis is incomplete: {exc}") from exc
    from los.deadlines.escrow_evidence import payment_conflict

    conflict = payment_conflict(
        rt,
        request,
        body["first_payment_date"],
        mortgage,
        loan_condition=body["loan_condition"],
        monthly=estimate.monthly,
        payment_basis=payment_basis,
        other_monthly=other_monthly,
    )
    if conflict:
        raise FactError(conflict)
    if any(rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() is None for doc in documents):
        raise FactError("The account and each charge need a recorded source document.")
    payload = {
        "credit_request_id": request,
        "account_document_id": documents[0],
        "analysis_document_id": documents[1],
        "analysis_at": analysis_at.isoformat(),
        "first_payment_date": body["first_payment_date"].isoformat(),
        "charges": body["charges"],
        "loan_condition": body["loan_condition"],
        "mortgage_payment": str(mortgage),
        "payment_basis": payment_basis,
        "other_monthly": str(other_monthly),
        "payment_document_id": body.get("payment_document_id"),
        "limits": {key: str(value) for key, value in limits.items()},
    }
    event = record_event(
        rt, app, ESTABLISHED, by=call.user["user_id"], occurred_at=when, payload=payload, evidence=documents
    )
    return {"event_id": event.event_id, "initial_deposit": str(estimate.initial_deposit)}


@operation(
    "escrow.record_settlement",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/escrow-settlements",
    summary="Record actual settlement for an escrow account",
    roles=("loan_officer", "closer", "compliance"),
    body={"account_event_id": "Int", "settlement_at": "Timestamp", "settlement_document_id": "Id"},
)
def record_settlement(call: Call) -> dict:
    """Record the actual settlement independently of consummation."""
    from los.deadlines.escrow_evidence import valid_account
    from los.workflow.events import events_of

    app, request = call.path["application_id"], call.path["credit_request_id"]
    when, document = call.body["settlement_at"], call.body["settlement_document_id"]
    account = next(
        (
            event
            for event in events_of(call.rt, app, ESTABLISHED)
            if event.event_id == call.body["account_event_id"]
            and event.payload.get("credit_request_id") == request
            and valid_account(call.rt, event)
        ),
        None,
    )
    if account is None or when.tzinfo is None or when.utcoffset() is None or when > call.rt.clock.now():
        raise FactError("Select an account and give an actual past settlement time.")
    if not call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (document,)).fetchone():
        raise FactError("Record the settlement source document.")
    previous = [
        event
        for event in events_of(call.rt, app, "escrow_settlement_recorded")
        if event.payload.get("credit_request_id") == request
    ]
    if any(event.occurred_at != when for event in previous):
        raise FactError("The actual settlement time conflicts with earlier settlement evidence.")
    event = record_event(
        call.rt,
        app,
        "escrow_settlement_recorded",
        by=call.user["user_id"],
        occurred_at=when,
        payload={"credit_request_id": request, "account_event_id": account.event_id, "document_id": document},
        evidence=[document],
    )
    return {"event_id": event.event_id}


register_event_type("escrow_settlement_recorded", "Actual settlement for a specified escrow account")


def _account(call, account_id):
    from los.deadlines.escrow_evidence import valid_account
    from los.workflow.events import events_of

    app, request = call.path["application_id"], call.path["credit_request_id"]
    account = next(
        (
            event
            for event in events_of(call.rt, app, ESTABLISHED)
            if str(event.event_id) == str(account_id)
            and event.payload.get("credit_request_id") == request
            and event.occurred_at <= call.rt.clock.now()
            and valid_account(call.rt, event)
        ),
        None,
    )
    if account is None:
        raise NotFound("There is no matching established account.")
    return account


@operation(
    "escrow.preview_statement",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/escrow-accounts/{account_event_id}/statement",
    summary="Preview the initial escrow account statement",
    roles=("loan_officer", "closer", "compliance", "examiner"),
)
@implements("232", "N-19")
def preview_statement(call: Call) -> dict:
    return statement_content(_account(call, call.path["account_event_id"]))


@operation(
    "escrow.record_statement",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/escrow-statements",
    summary="Record delivery of an initial escrow account statement",
    roles=("loan_officer", "closer", "compliance"),
    body={
        "account_event_id": "Int",
        "recipient_party_id": "Id",
        "provided_at": "Timestamp",
        "delivery_method": "Text",
        "statement_document_id": "Id",
        "delivery_document_id": "Id",
        "content_confirmed": "Bool",
    },
)
@implements("232", "N-19", "AT-52")
def record_statement(call: Call) -> dict:
    from los.deadlines.respa_counseling import primary_recipient

    account, body, rt = _account(call, call.body["account_event_id"]), call.body, call.rt
    app, request = call.path["application_id"], call.path["credit_request_id"]
    when = body["provided_at"]
    if when.tzinfo is None or when.utcoffset() is None or when > rt.clock.now() or when < account.occurred_at:
        raise FactError("Give an actual provision time on or after establishment.")
    if body["delivery_method"] not in ("in_person", "us_mail") or not primary_recipient(
        rt, app, body["recipient_party_id"]
    ):
        raise FactError("Identify a primary borrower and a supported written delivery method.")
    if body["content_confirmed"] is not True:
        raise FactError("Confirm that the statement document contains the previewed account details.")
    documents = [body["statement_document_id"], body["delivery_document_id"]]
    if documents[0] == documents[1] or any(
        not rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() for doc in documents
    ):
        raise FactError("Record separate statement and delivery evidence documents.")
    from los.db.connection import transaction
    from los.notices.send import send_notice

    with transaction(rt.conn):
        communication = send_notice(
            rt,
            app,
            "N-19",
            recipient_party_ids=[body["recipient_party_id"]],
            method=body["delivery_method"],
            by=call.user["user_id"],
            data=statement_content(account),
            sent_at=when,
            event_details={"account_event_id": account.event_id, "credit_request_id": request},
        )[0]
        return _record_statement_event(call, account, documents, communication)


def _record_statement_event(call, account, documents, communication):
    rt, body = call.rt, call.body
    app, request = call.path["application_id"], call.path["credit_request_id"]
    when = body["provided_at"]
    payload = {
        "credit_request_id": request,
        "account_event_id": account.event_id,
        "communication_id": communication,
        "recipient_party_id": body["recipient_party_id"],
        "delivery_method": body["delivery_method"],
        "statement_document_id": documents[0],
        "delivery_document_id": documents[1],
        "content_confirmed": True,
        "content": statement_content(account),
    }
    event = record_event(
        rt,
        app,
        "escrow_statement_provided",
        by=call.user["user_id"],
        occurred_at=when,
        payload=payload,
        evidence=documents,
    )
    return {"event_id": event.event_id}


register_event_type("escrow_statement_provided", "Documented provision of an initial escrow statement")
