"""Valuation: order a valuation, complete it, and mark the one that the decision relies on.

Specification Part II section 3.5 (`VALUATION`), requirements 016, 037 and 054. Completion records EV-08, which
starts the ECOA copy clock.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from los.db.connection import transaction
from los.errors import FactError
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import application_of, create_row, record_facts
from los.spec import implements
from los.workflow.events import record_event

OBSERVED = "staff_observed"
THIRD_PARTY = "third_party"


def _applications(rt: Runtime, collateral_id: str) -> list[str]:
    found = application_of(rt, "collateral", collateral_id)
    if not found:
        raise FactError(f"The collateral '{collateral_id}' is not linked to an application.")
    return found


def _collateral_of(rt: Runtime, valuation_id: str) -> str:
    row = rt.conn.execute("SELECT collateral_id FROM valuation WHERE id = ?", (valuation_id,)).fetchone()
    if row is None:
        raise FactError(f"The valuation '{valuation_id}' does not exist.")
    return row[0]


@implements("016")
def order_valuation(rt: Runtime, collateral_id: str, *, by: str, evaluator_party_id: str) -> str:
    """Make a `valuation` for a collateral. The ordering user is the `collected_by` of its first fact."""
    applications = _applications(rt, collateral_id)
    with transaction(rt.conn):
        valuation_id = create_row(rt, "valuation", by=by, parents={"collateral_id": collateral_id})
        record_facts(rt, "valuation", valuation_id, {"evaluator_party_id": evaluator_party_id}, by=by, source=OBSERVED)
        for application_id in applications:
            run_rules(rt, application_id, by=by)
    return valuation_id


@implements("016", "054")
def complete_valuation(rt: Runtime, valuation_id: str, facts: Mapping[str, Any], *, by: str) -> None:
    """Store the result of a valuation, set `completed_at` and record EV-08 for each application.

    `completed_at` is the clock time unless `facts` has it.
    """
    applications = _applications(rt, _collateral_of(rt, valuation_id))
    values = dict(facts)
    values.setdefault("completed_at", rt.clock.now())
    with transaction(rt.conn):
        record_facts(rt, "valuation", valuation_id, values, by=by, source=THIRD_PARTY)
        for application_id in applications:
            record_event(
                rt,
                application_id,
                "EV-08",
                by=by,
                occurred_at=values["completed_at"],
                payload={"valuation_id": valuation_id},
            )
        for application_id in applications:
            run_rules(rt, application_id, by=by)


@implements("037")
def mark_relied_on(rt: Runtime, valuation_id: str, *, by: str) -> None:
    """Flag the valuation as the one that the decision relies on. The other valuations become false."""
    collateral_id = _collateral_of(rt, valuation_id)
    applications = _applications(rt, collateral_id)
    others = [
        row[0]
        for row in rt.conn.execute(
            "SELECT id FROM valuation WHERE collateral_id = ? AND id <> ? ORDER BY id", (collateral_id, valuation_id)
        )
    ]
    with transaction(rt.conn):
        for other in others:
            record_facts(
                rt,
                "valuation",
                other,
                {"relied_on_for_decision": False},
                by=by,
                source=OBSERVED,
                change_reason="Another valuation is relied on.",
            )
        record_facts(
            rt,
            "valuation",
            valuation_id,
            {"relied_on_for_decision": True},
            by=by,
            source=OBSERVED,
            change_reason="This valuation is relied on.",
        )
        for application_id in applications:
            run_rules(rt, application_id, by=by)
