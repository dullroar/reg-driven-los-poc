"""Staff-attested spouse and covered-member source records; no safe-harbor claim."""

from datetime import datetime

from los.db.connection import transaction
from los.errors import FactError
from los.operations.mla_coverage_draft import _doc, _request
from los.operations.registry import Call, operation
from los.rules.mla_order_period import longer_than_thirty_days
from los.spec import implements
from los.workflow.events import record_event, register_event_type

EVENT = "mla_spouse_status_attested_draft"
register_event_type(EVENT, "Staff reviewed scoped spouse and active-duty sources")


def _time(value):
    try:
        result = value if isinstance(value, datetime) else datetime.fromisoformat(value)
        if result.tzinfo is None or result.utcoffset() is None:
            raise ValueError
        return result
    except (ValueError, TypeError):
        raise FactError("Supply an offset for each evidence period.") from None


@operation(
    "mla_draft.spouse_status",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/spouse-status",
    summary="Record staff-reviewed spouse and service evidence",
    roles=("loan_officer", "underwriter", "compliance"),
    body={
        "party_id": "Id",
        "member_party_id": "Id",
        "relationship": "Text",
        "relationship_start": "Timestamp",
        "relationship_end": "Timestamp",
        "authority": "Text",
        "order_start": "Timestamp",
        "order_end": "Timestamp",
        "relationship_document_id": "Id",
        "order_document_id": "Id",
        "relationship_source_reference": "Text",
        "order_source_reference": "Text",
    },
)
@implements("240", "241", "AR-21")
def record_spouse(call: Call) -> dict:
    """Record staff-attested source contents; documents are not independently verified."""
    app, request = _request(call)
    b = call.body
    links = call.rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (app, b["party_id"])
    ).fetchall()

    def value(entity, ident, attr):
        fact = call.rt.store.get(entity, ident, attr)
        return fact.value if fact else None

    if value("party", b["party_id"], "party_kind") != "individual" or not any(
        value("application_party", row[0], "role") in ("applicant", "co_applicant", "borrower", "co_borrower")
        and value("application_party", row[0], "liability") == "primary"
        for row in links
    ):
        raise FactError("Select a primary individual consumer on this application.")
    if b["member_party_id"] == b["party_id"] or value("party", b["member_party_id"], "party_kind") != "individual":
        raise FactError("Select a different recorded covered member.")
    docs = [b["relationship_document_id"], b["order_document_id"]]
    if docs[0] == docs[1]:
        raise FactError("Supply distinct relationship and service documents.")
    for doc in docs:
        _doc(call.rt, doc)
    if (
        b["relationship"] != "spouse"
        or b["authority"] not in ("title_10", "title_14", "title_32")
        or not b["relationship_source_reference"].strip()
        or not b["order_source_reference"].strip()
    ):
        raise FactError("Document the spouse relationship and supported service authority.")
    rs, re, start, end = (
        _time(b[key]) for key in ("relationship_start", "relationship_end", "order_start", "order_end")
    )
    now = call.rt.clock.now()
    if not (rs <= now < re and start <= now < end and longer_than_thirty_days(start, end)):
        raise FactError("Both documented periods must cover today and the order must exceed 30 days.")
    payload = {
        "credit_request_id": request,
        **{
            key: b[key]
            for key in (
                "party_id",
                "member_party_id",
                "relationship",
                "authority",
                "relationship_document_id",
                "order_document_id",
                "relationship_source_reference",
                "order_source_reference",
            )
        },
        "relationship_start": rs.isoformat(),
        "relationship_end": re.isoformat(),
        "order_start": start.isoformat(),
        "order_end": end.isoformat(),
    }
    with transaction(call.rt.conn):
        event = record_event(call.rt, app, EVENT, by=call.user["user_id"], payload=payload, evidence=docs)
        from los.rules.engine import run_rules

        run_rules(call.rt, app)
    return {"status_event_id": event.event_id, "safe_harbor": "not_established"}
