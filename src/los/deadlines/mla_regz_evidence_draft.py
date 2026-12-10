"""Separate staff-attested Reg Z source records; no content authentication or transmission."""

from los.services.mla_disclosure_adapter import current_terms_id
from los.workflow.events import events_of

EVENT = "mla_regz_package_attested_draft"


def current_term(rt, app, request):
    return current_terms_id(rt, app, request, "executed") or current_terms_id(rt, app, request, "approved")


def assessed(rt, app, request, party, obligation):
    from los.rules.base import RuleContext, evaluate
    from los.rules.sources import DatabaseSource

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)

    class CurrentContext(RuleContext):
        def outcome(self, rule_id, subject_id):
            if rule_id == "AR-01":
                return evaluate("AR-01", RuleContext(source, rt.clock.today()), subject_id)
            return super().outcome(rule_id, subject_id)

    if evaluate("AR-03", CurrentContext(source, rt.clock.today()), request).outcome != "covered":
        return None
    from los.deadlines.ended_duties import lifecycle

    epoch = lifecycle(rt, app).epoch
    term = current_term(rt, app, request)
    if not term or obligation is None or obligation > rt.clock.now():
        return None
    for event in reversed(events_of(rt, app, EVENT)):
        p = event.payload
        if (
            (epoch is not None and (event.occurred_at, event.event_id) <= (epoch.occurred_at, epoch.event_id))
            or p.get("credit_request_id") != request
            or p.get("party_id") != party
            or str(p.get("term_set_id")) != term
            or event.occurred_at > obligation
            or event.occurred_at > rt.clock.now()
            or event.recorded_at > rt.clock.now()
            or p.get("disclosure_kind") != "closed_end_complete_package"
            or not isinstance(p.get("content_version"), str)
            or not p["content_version"].strip()
            or not isinstance(p.get("source_reference"), str)
            or not p["source_reference"].strip()
        ):
            continue
        a, b = p.get("disclosure_document_id"), p.get("acknowledgement_document_id")
        if (
            not isinstance(a, str)
            or not isinstance(b, str)
            or a == b
            or a not in event.evidence_document_ids
            or b not in event.evidence_document_ids
        ):
            continue
        kind = rt.store.get("document", a, "document_type")
        if not kind or kind.value != "notice" or kind.fact_id != p.get("document_type_fact_id"):
            continue
        digest = rt.store.get("document", a, "hash")
        if not digest or digest.fact_id != p.get("content_hash_fact_id") or digest.value != p.get("content_hash"):
            continue
        if any(rt.conn.execute("SELECT 1 FROM document WHERE id=?", (d,)).fetchone() is None for d in (a, b)):
            continue
        return event.event_id
    return None
