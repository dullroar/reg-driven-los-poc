"""Fresh scoped coverage bridge; unrelated unproved consumer scope is not classified."""

import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.rules import determinations, mla_personal_scope, respa_property
from los.rules.base import RuleContext, evaluate
from los.rules.sources import DatabaseSource
from los.workflow.events import events_of


def _historical_scope(rt, source, app, request):
    """Prove that this exact unchanged request predates every D24 adoption."""
    try:
        now = rt.clock.now()
        if now.tzinfo is None or now.utcoffset() is None:
            return False
        zone = ZoneInfo(INSTITUTION_ZONE)

        def local_day(raw):
            value = raw if isinstance(raw, datetime) else datetime.fromisoformat(raw)
            if value.tzinfo is None or value.utcoffset() is None or value > now:
                raise ValueError("unreliable event time")
            return value.astimezone(zone).date()

        app_row = rt.conn.execute("SELECT created_at FROM application WHERE id=?", (app,)).fetchone()
        request_row = rt.conn.execute(
            "SELECT created_at FROM credit_request WHERE id=? AND application_id=?", (request, app)
        ).fetchone()
        received = rt.store.get("application", app, "received_at")
        if app_row is None or request_row is None or received is None:
            return False
        days = [
            local_day(app_row["created_at"]),
            local_day(request_row["created_at"]),
            local_day(received.value),
            local_day(received.collected_at),
        ]
        if local_day(received.value) > local_day(request_row["created_at"]):
            return False
        ctx = RuleContext(source, rt.clock.today())
        keys = (
            "permitted_source",
            "covered_person_scope",
            "simulator_not_safe_harbor",
            "stale_or_unclear_review",
            "own_method_not_relied_on",
        )
        selections = [
            ctx.policy_adoption(
                f"lender.d24.{key}", unit="none", selector="event_date", value_type="text", as_of=max(days)
            )
            for key in keys
        ]
        if any(item.status != "before_adoption" for item in selections):
            return False
        if len({item.bundle_id for item in selections}) != 1:
            return False
        cutoff = min(datetime.fromisoformat(item.first_start).date() for item in selections)
        if max(days) >= cutoff:
            return False
        # Each current fact version and each member row belongs to this request only.
        mla_personal_scope.snapshot(ctx, request)
        respa_property.current_scope(ctx, request)
        for field in ("product_id", "maturity_date", "expected_closing_date", "primary_purpose_analysis"):
            ctx.fact("credit_request", request, field, default=None)
        for version in ctx.facts_read.values():
            row = rt.conn.execute("SELECT collected_at FROM fact WHERE fact_id=?", (version,)).fetchone()
            if row is None or local_day(row["collected_at"]) >= cutoff:
                return False
        rows = list(rt.conn.execute("SELECT created_at FROM purpose_allocation WHERE credit_request_id=?", (request,)))
        rows += list(
            rt.conn.execute(
                "SELECT l.created_at AS link_at, c.created_at AS collateral_at FROM collateral_link l "
                "JOIN collateral c ON c.id=l.collateral_id WHERE l.credit_request_id=?",
                (request,),
            )
        )
        rows += list(
            rt.conn.execute(
                "SELECT s.created_at FROM structure s JOIN collateral_link l ON l.collateral_id=s.collateral_id "
                "WHERE l.credit_request_id=?",
                (request,),
            )
        )
        return all(local_day(timestamp) < cutoff for row in rows for timestamp in row)
    except (AttributeError, KeyError, TypeError, ValueError, sqlite3.Error):
        return False


def coverage_evaluation(rt, app, request):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)

    class FreshContext(RuleContext):
        def raw_outcome(self, rule_id, subject_id):
            if rule_id == "AR-01":
                return evaluate("AR-01", RuleContext(source, rt.clock.today()), subject_id)
            return super().raw_outcome(rule_id, subject_id)

    current = evaluate("AR-21", FreshContext(source, rt.clock.today()), request)
    if current.outcome in ("covered", "not_covered"):
        if isinstance(current.details, dict) and current.details.get("policy_status") == "unavailable":
            return "review", True
        if isinstance(current.details, dict) and current.details.get("legal_source_status") == "unavailable":
            if current.outcome != "not_covered" or not _historical_scope(rt, source, app, request):
                return "review", True
            return "historical_operational", False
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
