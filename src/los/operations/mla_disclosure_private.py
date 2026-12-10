"""Private C06 documentary attestations and a fictional preview, with no delivery."""

from datetime import datetime

from los.db.connection import transaction
from los.deadlines.mla_regz_evidence_draft import EVENT as REGZ_EVENT
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.services.mla_disclosure_adapter import current_terms_id
from los.spec import implements
from los.workflow.events import record_event, register_event_type

EVENT = "mla_disclosure_in_person_attested_draft"
register_event_type(EVENT, "Staff attested actual scoped written and in-person MLA disclosure")


def _scope(call):
    app, request = call.path["application_id"], call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    if row is None or row[0] != app:
        raise NotFound("There is no such credit request on this application.")
    return app, request


def _instant(raw, now):
    try:
        value = raw if isinstance(raw, datetime) else datetime.fromisoformat(raw)
        if value.tzinfo is None or value.utcoffset() is None or value > now:
            raise ValueError
        return value
    except (ValueError, TypeError):
        raise FactError("An attested provision time must have an offset and be in the past or present.") from None


@operation(
    "mla_disclosure_draft.record",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures",
    summary="Record staff-attested written and in-person MLA provision",
    roles=("loan_officer", "compliance"),
    body={
        "party_id": "Id",
        "term_set_id": "Int",
        "written_document_id": "Id",
        "oral_document_id": "Id",
        "written_at": "Timestamp",
        "oral_at": "Timestamp",
        "retainable": "Bool",
        "mapr_statement": "Bool",
        "payment_description": "Bool",
        "scope_attested": "Bool",
        "method": "Text",
    },
)
@implements("245")
def record(call: Call) -> dict:
    """Append a staff attestation, not independent authentication or an act of sending."""
    app, request = _scope(call)
    b = call.body
    with transaction(call.rt.conn):
        term = current_terms_id(call.rt, app, request, "approved")
        if term is None or str(b["term_set_id"]) != term:
            raise FactError("Use the current approved terms for this request.")
        links = call.rt.conn.execute(
            "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (app, b["party_id"])
        ).fetchall()

        def value(entity, entity_id, name):
            fact = call.rt.store.get(entity, entity_id, name)
            return fact.value if fact is not None else None

        if value("party", b["party_id"], "party_kind") != "individual" or not any(
            value("application_party", row[0], "role") in ("applicant", "co_applicant", "borrower", "co_borrower")
            and value("application_party", row[0], "liability") == "primary"
            for row in links
        ):
            raise FactError("Select a primary individual borrower on this application.")
        docs = [b["written_document_id"], b["oral_document_id"]]
        if docs[0] == docs[1] or any(
            not call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() for doc in docs
        ):
            raise FactError("Select distinct recorded written and oral provision evidence.")
        if b["method"] != "in_person" or any(
            b[k] is not True for k in ("retainable", "mapr_statement", "payment_description", "scope_attested")
        ):
            raise FactError("Complete the in-person, content, retention and document-scope attestations.")
        written_at = _instant(b["written_at"], call.rt.clock.now())
        oral_at = _instant(b["oral_at"], call.rt.clock.now())
        row = call.rt.conn.execute("SELECT recorded_at FROM term_set WHERE term_set_id=?", (int(term),)).fetchone()
        try:
            terms_at = datetime.fromisoformat(row[0])
            if terms_at.tzinfo is None or min(written_at, oral_at) < terms_at:
                raise ValueError
        except (ValueError, TypeError):
            raise FactError("The attested disclosures must follow the recorded terms.") from None
        payload = {
            "credit_request_id": request,
            "party_id": b["party_id"],
            "term_set_id": int(term),
            "written_at": written_at.isoformat(),
            "oral_at": oral_at.isoformat(),
            "written_document_id": docs[0],
            "oral_document_id": docs[1],
            "attestation": {
                "retainable": True,
                "mapr_statement": True,
                "payment_description": True,
                "scope_attested": True,
                "method": "in_person",
            },
        }
        event = record_event(
            call.rt,
            app,
            EVENT,
            by=call.user["user_id"],
            occurred_at=max(written_at, oral_at),
            payload=payload,
            evidence=docs,
        )
    return {"event_id": event.event_id, "term_set_id": int(term), "attested_by": event.recorded_by}


@operation(
    "mla_disclosure_draft.preview",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/preview",
    summary="Preview a fictional MLA disclosure summary",
    roles=("loan_officer", "underwriter", "compliance", "examiner"),
)
def preview(call: Call) -> dict:
    """Return a fictional summary only; this does not create delivery evidence."""
    from los.notices.render import render

    app, request = _scope(call)
    data = n20_preview_data(call.rt, app, request, call.query.get("recipient_party_id"))
    shown = render("N-20", data)
    return {
        "template_id": "N-20",
        "simulation": True,
        "sent": False,
        "term_set_id": data["term_set_id"],
        "text": shown.text,
        "data_snapshot": shown.data_snapshot,
    }


@operation(
    "mla_disclosure_draft.evidence_status",
    "GET",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/evidence-status",
    summary="Inspect scoped military disclosure evidence",
    roles=("loan_officer", "underwriter", "compliance", "examiner"),
)
def evidence_status(call: Call) -> dict:
    """Read currently attested acts, as of now; this is not an obligation or a finding about applicability."""
    from los.deadlines.mla_disclosure_evidence_private import assess_party, obligation_time

    app, request = _scope(call)
    rows = call.rt.conn.execute("SELECT id,party_id FROM application_party WHERE application_id=?", (app,)).fetchall()
    parties = []
    for row in rows:
        role = call.rt.store.get("application_party", row["id"], "role")
        liability = call.rt.store.get("application_party", row["id"], "liability")
        kind = call.rt.store.get("party", row["party_id"], "party_kind")
        if (
            role
            and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
            and liability
            and liability.value == "primary"
            and kind
            and kind.value == "individual"
        ):
            parties.append(row["party_id"])
    parties = sorted(set(parties))
    items = [
        {
            "party_id": party,
            "status": assess_party(call.rt, app, request, party, obligation_at=obligation_time(call.rt, app)).status,
        }
        for party in parties
    ]
    from los.deadlines.mla_regz_evidence_draft import assessed as assess_regz

    obligation = obligation_time(call.rt, app)
    regz = [assess_regz(call.rt, app, request, party, obligation) for party in parties]
    return {
        "n20_evidence_status": "staff_attested"
        if items and all(item["status"] == "met" for item in items) and regz and all(regz)
        else "review",
        "reg_z_status": "attested" if regz and all(regz) else "review",
        "reg_z_evidence_type": "staff_attestation",
        "status": "met" if items and all(item["status"] == "met" for item in items) else "review",
        "parties": items,
        "evidence_type": "staff_attestation",
    }


TOLLFREE_EVENT = "mla_disclosure_tollfree_attested_draft"
register_event_type(TOLLFREE_EVENT, "Staff attested written disclosure and toll-free availability evidence")


@operation(
    "mla_disclosure_draft.tollfree",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/tollfree",
    summary="Record written and toll-free MLA disclosure evidence",
    roles=("loan_officer", "compliance"),
    body={
        "party_id": "Id",
        "term_set_id": "Int",
        "written_document_id": "Id",
        "availability_document_id": "Id",
        "written_at": "Timestamp",
        "available_from": "Timestamp",
        "available_through": "Timestamp",
        "toll_free_number": "Text",
        "placed_number": "Text",
        "number_placement": "Text",
        "scope_attested": "Bool",
        "retainable": "Bool",
        "mapr_statement": "Bool",
        "payment_description": "Bool",
        "toll_free": "Bool",
        "reasonable_duration": "Bool",
    },
)
@implements("245")
def tollfree(call: Call) -> dict:
    """Record staff attestations of a number placed in the written disclosure and observed availability."""
    from los.deadlines.respa_counseling import primary_recipient

    app, request = _scope(call)
    b = call.body
    with transaction(call.rt.conn):
        term = current_terms_id(call.rt, app, request, "approved")
        if term is None or str(b["term_set_id"]) != term:
            raise FactError("Use current approved terms for this request.")
        kind = call.rt.store.get("party", b["party_id"], "party_kind")
        if not kind or kind.value != "individual" or not primary_recipient(call.rt, app, b["party_id"]):
            raise FactError("Select a primary individual borrower.")
        docs = [b["written_document_id"], b["availability_document_id"]]
        if docs[0] == docs[1] or any(
            not call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() for doc in docs
        ):
            raise FactError("Select distinct written disclosure and availability evidence.")
        if (
            b["number_placement"] != "written_disclosure"
            or not b["toll_free_number"].strip()
            or b["placed_number"] != b["toll_free_number"]
            or any(
                b[k] is not True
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
            raise FactError("Document matching toll-free placement, contents, availability and scope.")
        w, start, end = (
            _instant(b[key], call.rt.clock.now()) for key in ("written_at", "available_from", "available_through")
        )
        terms_at = _instant(
            call.rt.conn.execute("SELECT recorded_at FROM term_set WHERE term_set_id=?", (int(term),)).fetchone()[0],
            call.rt.clock.now(),
        )
        if w < terms_at or start > w or end < w:
            raise FactError("The observed availability must cover provision after the current terms were recorded.")
        payload = {
            **b,
            "credit_request_id": request,
            "written_at": w.isoformat(),
            "available_from": start.isoformat(),
            "available_through": end.isoformat(),
        }
        event = record_event(
            call.rt, app, TOLLFREE_EVENT, by=call.user["user_id"], occurred_at=end, payload=payload, evidence=docs
        )
    return {"event_id": event.event_id, "term_set_id": int(term), "attested_by": event.recorded_by}


def n20_preview_data(rt, app, request, party):
    """Build a fictional preview from one primary consumer and current approved terms."""
    from los.workflow.terms import current_terms

    if (
        not isinstance(request, str)
        or rt.conn.execute("SELECT 1 FROM credit_request WHERE id=? AND application_id=?", (request, app)).fetchone()
        is None
    ):
        raise FactError("Select a credit request on this application.")
    rows = rt.conn.execute("SELECT id,party_id FROM application_party WHERE application_id=?", (app,)).fetchall()

    def fact(entity, key, name):
        value = rt.store.get(entity, key, name)
        return value.value if value is not None else None

    primaries = {
        r["party_id"]
        for r in rows
        if fact("application_party", r["id"], "role") in ("applicant", "co_applicant", "borrower", "co_borrower")
        and fact("application_party", r["id"], "liability") == "primary"
        and fact("party", r["party_id"], "party_kind") == "individual"
    }
    if party is None and len(primaries) == 1:
        party = next(iter(primaries))
    if party not in primaries:
        raise FactError("Select a primary individual applicant on this application.")
    name = fact("party", party, "legal_name")
    term_id = current_terms_id(rt, app, request, "approved")
    terms = current_terms(rt, request, "approved")
    if not name or not term_id or not terms:
        raise FactError("The applicant name and approved credit terms need review.")
    return {
        "mode": "simulation",
        "credit_request_id": request,
        "recipient_party_id": party,
        "recipient_name": name,
        "term_set_id": int(term_id),
        "amount": f"{terms['amount']:,.2f}",
        "payment_amount": f"{terms['payment_amount']:,.2f}",
        "payment_frequency": terms["payment_frequency"],
        "first_payment_date": terms["first_payment_date"].isoformat(),
        "maturity_date": terms["maturity_date"].isoformat(),
    }


register_event_type(REGZ_EVENT, "Staff attested a separately provided Regulation Z package.")


@operation(
    "mla_disclosure_draft.regz_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/mla/disclosures/reg-z-evidence",
    summary="Record separately provided Regulation Z evidence",
    roles=("loan_officer", "compliance"),
    body={
        "party_id": "Id",
        "term_set_id": "Int",
        "disclosure_document_id": "Id",
        "acknowledgement_document_id": "Id",
        "content_version": "Text",
        "source_reference": "Text",
        "provided_at": "Timestamp",
        "disclosure_kind": "Text",
    },
)
def regz_evidence(call: Call) -> dict:
    """Staff-attested records only; this does not authenticate content or transmit disclosures."""
    from los.deadlines.mla_regz_evidence_draft import current_term
    from los.deadlines.respa_counseling import primary_recipient

    app, req = _scope(call)
    b = call.body
    term = current_term(call.rt, app, req)
    if not term or str(b["term_set_id"]) != term:
        raise FactError("Select the current exact terms for this credit request.")
    if not primary_recipient(call.rt, app, b["party_id"]):
        raise FactError("Select a primary applicant on this application.")
    kind = call.rt.store.get("party", b["party_id"], "party_kind")
    form = call.rt.store.get("credit_request", req, "credit_form")
    if not kind or kind.value != "individual" or not form or form.value != "closed_end":
        raise FactError("This evidence path supports a primary individual and closed-end credit.")
    if (
        b["disclosure_kind"] != "closed_end_complete_package"
        or not b["source_reference"].strip()
        or not b["content_version"].strip()
    ):
        raise FactError("Identify the reviewed disclosure package and its exact content version.")
    docs = (b["disclosure_document_id"], b["acknowledgement_document_id"])
    if docs[0] == docs[1] or any(
        not call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (d,)).fetchone() for d in docs
    ):
        raise FactError("Select distinct recorded disclosure and acknowledgement sources.")
    doc_type = call.rt.store.get("document", docs[0], "document_type")
    if not doc_type or doc_type.value != "notice":
        raise FactError("The disclosed package must be recorded as a notice.")
    import re

    digest = call.rt.store.get("document", docs[0], "hash")
    if not digest or not isinstance(digest.value, str) or not re.fullmatch(r"[0-9a-f]{64}", digest.value):
        raise FactError("Record a SHA-256 identifier for the disclosed package version.")
    when = _instant(b["provided_at"], call.rt.clock.now())
    row = call.rt.conn.execute("SELECT recorded_at FROM term_set WHERE term_set_id=?", (int(term),)).fetchone()
    if row is None or when < _instant(row["recorded_at"], call.rt.clock.now()):
        raise FactError("The provision evidence must follow the recorded terms.")
    payload = {
        "credit_request_id": req,
        "party_id": b["party_id"],
        "term_set_id": int(term),
        "disclosure_document_id": docs[0],
        "acknowledgement_document_id": docs[1],
        "document_type_fact_id": doc_type.fact_id,
        "content_hash_fact_id": digest.fact_id,
        "content_hash": digest.value,
        "content_version": b["content_version"],
        "source_reference": b["source_reference"],
        "disclosure_kind": b["disclosure_kind"],
    }
    with transaction(call.rt.conn):
        event = record_event(
            call.rt, app, REGZ_EVENT, by=call.user["user_id"], occurred_at=when, payload=payload, evidence=list(docs)
        )
    return {"event_id": event.event_id, "verification": "staff_attested_not_independently_authenticated"}
