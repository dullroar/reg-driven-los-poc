"""Party relationship operations.

Specification Part II section 3.2, requirements 006, 044 and 098. An operation here reads the call and calls
one service function. It holds no rule and no threshold.
"""

from __future__ import annotations

from los.operations.applications import decode_values
from los.operations.registry import Call, NotFound, operation
from los.services import intake
from los.services import relationships as relationship_service


def _party(call: Call, party_id: str) -> str:
    if call.rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (party_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no party {party_id}")
    return party_id


@operation(
    "parties.add_relationship",
    "POST",
    "/parties/{party_id}/relationships",
    summary="Record a relationship from one party to another party",
    roles=("loan_officer", "customer_service_rep"),
    body={"to_party_id": "Id", "values": "Object", "source": "Code?"},
)
def add_relationship(call: Call) -> dict:
    """Result: `{"ok": true, "relationship_id"}`. The link is directed: the party of the path is the first party
    (for `owns`, the owner) and `to_party_id` is the second. `values` has the attributes of `party_relationship`
    as text and must give `relationship_type`. The default `source` is `applicant_stated`. 404 for an unknown
    party at either end. 422 `invalid_fact` (nothing written) for the same party at both ends or a value that
    the catalog refuses. To change a fact later, use `facts.record`."""
    from_party_id = _party(call, call.path["party_id"])
    to_party_id = _party(call, call.body["to_party_id"])
    relationship_id = relationship_service.add_relationship(
        call.rt,
        from_party_id,
        to_party_id,
        decode_values(call, "party_relationship", call.body["values"]),
        by=call.user["user_id"],
        source=call.body.get("source") or intake.STATED,
    )
    return {"ok": True, "relationship_id": relationship_id}
