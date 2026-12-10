"""Authenticated review of a credit request's primary purpose."""

from los.db.connection import transaction
from los.errors import FactError
from los.rules.ar01_primary_purpose import allocation_snapshot
from los.rules.base import RuleContext
from los.rules.engine import run_rules
from los.rules.sources import DatabaseSource
from los.runtime import Runtime


def record_analysis(
    rt: Runtime,
    credit_request_id: str,
    *,
    by: str,
    conclusion: str | None = None,
    reasons: str | None = None,
    confirm_previous: bool = False,
):
    """Record an actor-bound conclusion and the precise allocations it reviewed."""
    if not by or not by.strip():
        raise FactError("A named user must record the purpose analysis.")
    owner = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if owner is None:
        raise FactError("The credit request does not exist.")
    if confirm_previous and (conclusion is not None or reasons is not None):
        raise FactError("Confirm the previous analysis or give a new conclusion and reasons, not both.")
    with transaction(rt.conn):
        previous = rt.store.get("credit_request", credit_request_id, "primary_purpose_analysis")
        if confirm_previous:
            old = previous.value if previous else None
            if not isinstance(old, dict):
                raise FactError("There is no previous purpose analysis to confirm.")
            conclusion, reasons = old.get("conclusion"), old.get("reasons")
        if not isinstance(conclusion, str) or conclusion not in {
            "agricultural",
            "business_commercial",
            "consumer",
            "personal_family_household",
        }:
            raise FactError("Select a valid primary purpose conclusion.")
        if not isinstance(reasons, str) or not reasons.strip():
            raise FactError("Give the reasons for the purpose analysis.")
        context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        snapshot = allocation_snapshot(context, credit_request_id)
        if not snapshot:
            raise FactError("Record at least one purpose allocation before the analysis.")
        if any(not fields.get("amount") or not fields.get("purpose_class") for fields in snapshot.values()):
            raise FactError("Each purpose allocation needs an amount and purpose class before the analysis.")
        if confirm_previous and previous and previous.value.get("allocation_versions") == snapshot:
            return previous, False
        value = {
            "conclusion": conclusion,
            "reasons": reasons.strip(),
            "analyst_user_id": by,
            "allocation_versions": snapshot,
        }
        if confirm_previous and previous:
            value["affirmed_fact_id"] = previous.fact_id
        if previous and previous.value == value:
            return previous, False
        fact = rt.store.set(
            "credit_request",
            credit_request_id,
            "primary_purpose_analysis",
            value,
            source="staff_observed",
            collected_by=by,
            change_reason="Purpose analysis reviewed",
        )
        run_rules(rt, owner["application_id"], by=by)
        return fact, True
