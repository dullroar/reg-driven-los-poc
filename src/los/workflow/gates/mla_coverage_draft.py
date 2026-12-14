"""Fresh scoped coverage bridge; unrelated unproved consumer scope is not classified."""

from los.rules import determinations
from los.rules.base import RuleContext, evaluate
from los.rules.sources import DatabaseSource
from los.workflow.events import events_of


def coverage_evaluation(rt, app, request):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)

    class FreshContext(RuleContext):
        def raw_outcome(self, rule_id, subject_id):
            if rule_id == "AR-01":
                return evaluate("AR-01", RuleContext(source, rt.clock.today()), subject_id)
            return super().raw_outcome(rule_id, subject_id)

    current = evaluate("AR-21", FreshContext(source, rt.clock.today()), request)
    if current.outcome in ("covered", "not_covered"):
        if isinstance(current.details, dict) and (
            current.details.get("legal_source_status") == "unavailable"
            or current.details.get("policy_status") == "unavailable"
        ):
            return "review", True
        consumers = current.details.get("consumers", []) if isinstance(current.details, dict) else []
        unknown = any(
            isinstance(item, dict) and item.get("status") not in ("covered", "not_covered") for item in consumers
        )
        return current.outcome, unknown
    if isinstance(current.details, dict) and current.details.get("basis") == "purchase_financed_cost_review":
        return "review", True
    old = determinations.current(rt.conn, "AR-21", request)
    if old is not None and old.outcome == "covered":
        return "review", True
    for event in reversed(events_of(rt, app, "mla_transaction_attested_draft")):
        payload = event.payload
        documents = event.evidence_document_ids
        # The typed personal writer admits these only after matching its exact
        # current terms. A later change still needs review, not an unscoped pass.
        written_agreement = payload.get("written_agreement_document_id")
        documented_personal = (
            payload.get("purpose") == "personal_loan"
            and type(payload.get("written_installment_count")) is int
            and payload["written_installment_count"] > 4
            and isinstance(written_agreement, str)
            and written_agreement in documents
        )
        if (
            event.occurred_at <= rt.clock.now()
            and event.recorded_at <= rt.clock.now()
            and payload.get("credit_request_id") == request
            and (documented_personal or payload.get("cash_out") is True)
            and payload.get("consumer_credit") is True
            and payload.get("reg_z_disclosures_apply") is True
            and documents
            and all(rt.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() for doc in documents)
        ):
            return "review", True
    return "unresolved_unscoped", False


def coverage_state(rt, app, request):
    return coverage_evaluation(rt, app, request)[0]
