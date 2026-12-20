"""Evidence-bound bounded MLA closed-end rate gate."""

from datetime import date
from decimal import Decimal, InvalidOperation

from los.calc.mapr_wrapper_private import Fee, quote
from los.spec import implements
from los.workflow.events import events_of
from los.workflow.gates import Blocker
from los.workflow.gates.mla_coverage_draft import coverage_evaluation, coverage_state
from los.workflow.terms import current_terms


def matching_terms(evidence, request, proposed):
    from los.workflow.decision import normalize_proposed_terms

    if not isinstance(evidence, dict) or evidence.get("credit_request_id") != request:
        return False
    stored = normalize_proposed_terms({request: evidence.get("terms")})
    current = normalize_proposed_terms(proposed)
    return bool(stored and current and request in current and stored[request] == current[request])


def assessed_quote(rt, application_id, request, terms, *, expected_advance_on=None):
    events = events_of(rt, application_id, "mla_mapr_attested_draft")
    event = next((e for e in reversed(events) if e.payload.get("credit_request_id") == request), None)
    valid = (
        event is not None
        and event.occurred_at <= rt.clock.now()
        and event.recorded_at <= rt.clock.now()
        and (expected_advance_on is None or event.payload.get("advance_on") == expected_advance_on.isoformat())
        and matching_terms(event.payload, request, terms)
        and event.payload.get("document_id") in event.evidence_document_ids
        and rt.conn.execute("SELECT 1 FROM document WHERE id=?", (event.payload.get("document_id"),)).fetchone()
        and event.payload.get("fee_ids")
        == [r["id"] for r in rt.conn.execute("SELECT id FROM fee WHERE credit_request_id=? ORDER BY rowid", (request,))]
    )
    fees = []
    if valid:
        for fee in event.payload.get("fees", []):
            versions = {
                r["attribute"]: r["fact_id"]
                for r in rt.conn.execute(
                    "SELECT attribute, fact_id FROM fact WHERE entity='fee' AND entity_id=? AND superseded_at IS NULL",
                    (fee["fee_id"],),
                )
            }
            if (
                versions != fee.get("versions")
                or fee.get("source_document_id") not in event.evidence_document_ids
                or not rt.conn.execute("SELECT 1 FROM document WHERE id=?", (fee.get("source_document_id"),)).fetchone()
            ):
                valid = False
                break
            try:
                fees.append(
                    Fee(
                        fee["fee_id"],
                        request,
                        fee["kind"],
                        Decimal(fee["amount"]),
                        fee["source_document_id"],
                        True,
                        True,
                        fee["timing"],
                    )
                )
            except (KeyError, InvalidOperation, TypeError):
                valid = False
                break
    if valid:
        try:
            from los.rules.sources import DatabaseSource
            from los.suite_data import read_los_setting

            source = DatabaseSource(rt.conn, rt.catalog, rt.params)
            binding = source.binding_status()
            if binding == "review":
                return None
            maximum = Decimal("36")
            if binding == "matched":
                day = date.fromisoformat(event.payload["advance_on"])
                row = read_los_setting(
                    rt.conn, "mla.mapr.maximum", day, unit="percent", selector="event_date", value_type="decimal"
                )
                if row is None or row.value < 0:
                    return None
                maximum = row.value
            values = event.payload["terms"]
            return quote(
                request,
                Decimal(values["amount"]),
                [Decimal(values["payment_amount"])],
                fees,
                schedule_verified=True,
                fees_complete=True,
                maximum_percent=maximum,
            )
        except (KeyError, ValueError, InvalidOperation, TypeError):
            pass
    return None


@implements("246")
def mapr_blockers(rt, application_id, gate_id, proposed_terms=None, *, expected_advance_on=None):
    blockers = []
    for row in rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id=? ORDER BY rowid", (application_id,)
    ):
        request = row["id"]
        coverage, consumer_review = coverage_evaluation(rt, application_id, request)
        if coverage == "covered" and consumer_review:
            blockers.append(
                Blocker(
                    gate_id.replace("-", "") + "_MLA_CONSUMER_REVIEW",
                    "Review the military lending status of each applicant for this credit request.",
                    "241",
                )
            )
        if coverage == "review":
            blockers.append(
                Blocker(
                    gate_id.replace("-", "") + "_MLA_COVERAGE_REVIEW",
                    "Review the current military lending coverage for this credit request.",
                    "240",
                )
            )
            continue
        if coverage != "covered":
            continue
        terms = proposed_terms
        if gate_id == "G-05":
            executed = current_terms(rt, request, "executed")
            terms = {request: executed} if executed else None
        result = assessed_quote(rt, application_id, request, terms, expected_advance_on=expected_advance_on)
        if result is None or result.status == "review":
            blockers.append(
                Blocker(
                    gate_id.replace("-", "") + "_MLA_MAPR_REVIEW",
                    "Record supported military lending rate evidence for this credit request.",
                    "242",
                )
            )
        elif result.status == "above":
            blockers.append(
                Blocker(
                    gate_id.replace("-", "") + "_MLA_MAPR_EXCEEDS",
                    "The military lending rate exceeds the applicable limit (32 CFR 232.4(b)).",
                    "242",
                )
            )
    return blockers


def prepayment_blockers(rt, application_id):
    """Positive recorded penalty blocks; absence or zero does not prove actual terms."""
    found = []
    for row in rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id=? ORDER BY rowid", (application_id,)
    ):
        request = row["id"]
        coverage = coverage_state(rt, application_id, request)
        months = rt.store.get("credit_request", request, "prepayment_penalty_months")
        if coverage == "covered" and months and type(months.value) is int and months.value > 0:
            found.append(
                Blocker(
                    "G05_MLA_PREPAYMENT_PROHIBITED",
                    "The recorded credit terms contain a prohibited prepayment penalty (32 CFR 232.8(h)).",
                    "243",
                )
            )
    return found
