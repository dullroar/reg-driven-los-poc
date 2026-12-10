"""Read scoped staff-attested disclosure events before a proposed obligation."""

from datetime import datetime

from los.services.mla_disclosure_adapter import current_terms_id
from los.services.mla_disclosure_assessment import Assessment, Evidence, assess
from los.workflow.events import events_of
from los.workflow.terms import FIELDS

EVENT = "mla_disclosure_in_person_attested_draft"


def _instant(value):
    try:
        result = datetime.fromisoformat(value)
        return result if result.tzinfo and result.utcoffset() is not None else None
    except (TypeError, ValueError):
        return None


def _current_term(rt, app, request):
    approved = current_terms_id(rt, app, request, "approved")
    if approved is None:
        return None
    executed = current_terms_id(rt, app, request, "executed")
    if executed is not None:
        a = rt.conn.execute("SELECT * FROM term_set WHERE term_set_id=?", (int(approved),)).fetchone()
        b = rt.conn.execute("SELECT * FROM term_set WHERE term_set_id=?", (int(executed),)).fetchone()
        if a is None or b is None or any(a[field] != b[field] for field in FIELDS):
            return None
    return approved


def obligation_time(rt, app, *, requested_day=None, candidate=None):
    """Use the proposed EV-16 instant, or actual first recorded EV-16 for historical review."""
    if candidate is not None:
        return candidate
    if requested_day is not None:
        return datetime.combine(requested_day, rt.clock.now().timetz())
    completed = [
        event
        for event in events_of(rt, app, "EV-16")
        if event.occurred_at <= rt.clock.now() and event.recorded_at <= rt.clock.now()
    ]
    return (
        min(completed, key=lambda event: (event.occurred_at, event.event_id)).occurred_at
        if completed
        else rt.clock.now()
    )


def assess_party(rt, app, request, party, *, obligation_at, not_before=None):
    """Assess explicit recorded acts; staff attestations are not independent document authentication."""
    term = _current_term(rt, app, request)
    if term is None or obligation_at > rt.clock.now():
        return Assessment("review")
    records = []
    for event in events_of(rt, app, EVENT):
        p = event.payload
        if (
            (
                not_before is not None
                and (event.occurred_at, event.event_id) <= (not_before.occurred_at, not_before.event_id)
            )
            or event.recorded_at > rt.clock.now()
            or event.occurred_at > obligation_at
            or p.get("credit_request_id") != request
            or p.get("party_id") != party
            or str(p.get("term_set_id")) != term
        ):
            continue
        att = p.get("attestation")
        if (
            not isinstance(att, dict)
            or att.get("method") != "in_person"
            or any(
                att.get(k) is not True
                for k in ("scope_attested", "retainable", "mapr_statement", "payment_description")
            )
        ):
            continue
        docs = (p.get("written_document_id"), p.get("oral_document_id"))
        if (
            not all(
                isinstance(doc, str)
                and doc in event.evidence_document_ids
                and rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone()
                for doc in docs
            )
            or docs[0] == docs[1]
        ):
            continue
        w, o = _instant(p.get("written_at")), _instant(p.get("oral_at"))
        if w is None or o is None or max(w, o) != event.occurred_at:
            continue
        records.extend(
            [
                Evidence(
                    "written",
                    request,
                    party,
                    term,
                    w,
                    f"{event.event_id}:written",
                    "actual",
                    retainable=True,
                    mapr_statement=True,
                    payment_description=True,
                ),
                Evidence(
                    "oral_in_person",
                    request,
                    party,
                    term,
                    o,
                    f"{event.event_id}:oral",
                    "actual",
                    mapr_statement=True,
                    payment_description=True,
                ),
            ]
        )
    for event in events_of(rt, app, "mla_disclosure_tollfree_attested_draft"):
        p = event.payload
        if (
            event.recorded_at > rt.clock.now()
            or event.occurred_at > obligation_at
            or (
                not_before is not None
                and (event.occurred_at, event.event_id) <= (not_before.occurred_at, not_before.event_id)
            )
            or p.get("credit_request_id") != request
            or p.get("party_id") != party
            or str(p.get("term_set_id")) != term
            or p.get("number_placement") != "written_disclosure"
            or p.get("placed_number") != p.get("toll_free_number")
            or any(
                p.get(k) is not True
                for k in (
                    "scope_attested",
                    "retainable",
                    "mapr_statement",
                    "payment_description",
                    "toll_free",
                    "reasonable_duration",
                )
            )
        ):
            continue
        docs = (p.get("written_document_id"), p.get("availability_document_id"))
        if docs[0] == docs[1] or not all(
            isinstance(d, str)
            and d in event.evidence_document_ids
            and rt.conn.execute("SELECT 1 FROM document WHERE id=?", (d,)).fetchone()
            for d in docs
        ):
            continue
        w, start, end = (_instant(p.get(k)) for k in ("written_at", "available_from", "available_through"))
        if not w or not start or not end or end != event.occurred_at:
            continue
        number = p.get("toll_free_number")
        wid = f"{event.event_id}:written"
        records.extend(
            [
                Evidence(
                    "written",
                    request,
                    party,
                    term,
                    w,
                    wid,
                    "actual",
                    retainable=True,
                    mapr_statement=True,
                    payment_description=True,
                    placed_number=number,
                ),
                Evidence(
                    "oral_tollfree",
                    request,
                    party,
                    term,
                    w,
                    f"{event.event_id}:oral",
                    "actual",
                    mapr_statement=True,
                    payment_description=True,
                    number_placement="written_disclosure",
                    placement_evidence_id=wid,
                    toll_free=True,
                    number=number,
                    available_from=start,
                    available_through=end,
                    reasonable_duration=True,
                ),
            ]
        )

    return assess(request, party, term, obligation_at, records, as_of=rt.clock.now())
