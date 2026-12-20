"""Bind MLA clause attestations to an exact proposed or current executed contract."""

from los.rules.mla_terms_draft import assess
from los.workflow.events import events_of
from los.workflow.gates import Blocker
from los.workflow.gates.mla_coverage_draft import coverage_state
from los.workflow.gates.mla_mapr_draft import assessed_quote, matching_terms


def _violation_label(citation, clauses):
    if citation == "232.8(c)":
        return " and ".join(
            label
            for key, label in (
                ("mandatory_arbitration", "mandatory arbitration"),
                ("onerous_legal_notice", "an onerous dispute notice requirement"),
            )
            if clauses.get(key) is True
        )
    if citation == "232.8(h)":
        return " and ".join(
            label
            for key, label in (
                ("prepayment_prohibited", "a prohibition on prepayment"),
                ("prepayment_penalty", "a prepayment penalty"),
            )
            if clauses.get(key) is True
        )
    if citation == "232.8(e)":
        return {
            "eft": "a prohibited repayment electronic transfer requirement",
            "direct_deposit": "a prohibited direct deposit condition",
            "post_extension_security": "prohibited security in later account deposits",
            "remote_check": "unauthorized remotely created checks",
            "postdated_controlled": "prohibited creditor-controlled postdated checks",
        }.get(clauses.get("account_access"), "prohibited access to the consumer's financial account")
    return {
        "232.8(a)": "a prohibited same-creditor rollover",
        "232.8(b)": "a waiver of legal recourse",
        "232.8(d)": "unreasonable notice before the consumer can take legal action",
        "232.8(f)": "prohibited motor vehicle title security",
        "232.8(g)": "a prohibited military allotment requirement",
    }[citation]


def terms_blockers(rt, app, gate, proposed_terms=None, *, expected_advance_on=None):
    blockers = []
    for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=? ORDER BY rowid", (app,)):
        req = row["id"]
        if coverage_state(rt, app, req) != "covered":
            continue
        stage = "offer" if gate == "G-03" else "executed"
        event = next(
            (
                e
                for e in reversed(events_of(rt, app, "mla_terms_attested_draft"))
                if e.payload.get("credit_request_id") == req and e.payload.get("stage") == stage
            ),
            None,
        )
        valid = (
            event is not None
            and event.occurred_at <= rt.clock.now()
            and event.recorded_at <= rt.clock.now()
            and event.payload.get("document_id") in event.evidence_document_ids
            and rt.conn.execute("SELECT 1 FROM document WHERE id=?", (event.payload.get("document_id"),)).fetchone()
        )
        terms = proposed_terms
        if stage == "offer":
            valid = valid and matching_terms(event.payload, req, terms)
        else:
            from los.workflow.terms import current_terms

            row = rt.conn.execute(
                "SELECT term_set_id FROM term_set WHERE credit_request_id=? AND stage='executed' "
                "ORDER BY term_set_id DESC LIMIT 1",
                (req,),
            ).fetchone()
            valid = valid and row is not None and row["term_set_id"] == event.payload.get("term_set_id")
            executed = current_terms(rt, req, "executed")
            terms = {req: executed} if executed else None
        prefix = gate.replace("-", "")
        if not valid:
            blockers.append(
                Blocker(prefix + "_MLA_TERMS_REVIEW", "Review the current military lending contract terms.", "243")
            )
            continue
        clauses = dict(event.payload.get("clauses") or {})
        rate = assessed_quote(rt, app, req, terms, expected_advance_on=expected_advance_on)
        clauses["mapr_within_limit"] = (
            (rate.status in ("below", "at_limit")) if rate and rate.status in ("below", "at_limit", "above") else None
        )
        result = assess(clauses)
        for citation in result.violations:
            suffix = citation.replace(".", "_").replace("(", "_").replace(")", "").upper()
            blockers.append(
                Blocker(
                    prefix + "_MLA_TERMS_" + suffix,
                    f"The documented contract includes {_violation_label(citation, clauses)} (32 CFR {citation}).",
                    "243",
                )
            )
        if result.review:
            blockers.append(
                Blocker(prefix + "_MLA_TERMS_REVIEW", "Review the documented military lending contract terms.", "243")
            )
    return blockers
