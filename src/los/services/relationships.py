"""Relationships between parties: ownership, control and the other directed links.

Specification Part II section 3.2, requirements 006, 044 and 098. The rules AR-14 and AR-15 read these rows.
A later change of a fact of a relationship goes through `record_facts`, as for any entity.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from los.db.connection import transaction
from los.errors import FactError
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import application_of, create_row, record_facts
from los.services.intake import STATED
from los.spec import implements


@implements("006")
def add_relationship(
    rt: Runtime,
    from_party_id: str,
    to_party_id: str,
    values: Mapping[str, Any],
    *,
    by: str,
    source: str = STATED,
) -> str:
    """Make a directed link from one party to another with its first facts, and return its ID.

    `values` must give `relationship_type`. The rules then run for each application of the two parties.
    A refused value raises `FactError` and nothing is written.
    """
    for party_id in (from_party_id, to_party_id):
        if rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (party_id,)).fetchone() is None:
            raise FactError(f"The party '{party_id}' does not exist.")
    if from_party_id == to_party_id:
        raise FactError("A relationship needs two different parties.", field="to_party_id")
    if "relationship_type" not in values:
        field = "party_relationship.relationship_type"
        raise FactError(f"{field}: give the relationship type.", field=field)
    with transaction(rt.conn):
        relationship_id = create_row(
            rt,
            "party_relationship",
            by=by,
            parents={"from_party_id": from_party_id, "to_party_id": to_party_id},
        )
        record_facts(rt, "party_relationship", relationship_id, values, by=by, source=source)
        # No determination has read the new row yet, so the fact listener does not start these runs.
        for application_id in application_of(rt, "party_relationship", relationship_id):
            run_rules(rt, application_id, by=by)
    return relationship_id
