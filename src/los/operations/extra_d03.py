"""Extra operations for the application screens: the valuations and the possible evaluators of one collateral.

`applications.get` does not list valuations. The screen needs their IDs to complete a valuation or to
mark one as relied on. Specification Part II section 3.5 (`VALUATION`).
"""

from __future__ import annotations

from los.operations.applications import current_values
from los.operations.registry import Call, NotFound, operation
from los.services import valuation as valuation_service


@operation(
    "valuations.list",
    "GET",
    "/collateral/{collateral_id}/valuation-list",
    summary="List the valuations of one collateral",
)
def list_valuations(call: Call) -> dict:
    """Result: `{"items": [{"valuation_id", <the facts of the valuation>}]}`, sorted by `valuation_id`. 404 for an
    unknown collateral."""
    collateral_id = call.path["collateral_id"]
    conn = call.rt.conn
    if conn.execute("SELECT 1 FROM collateral WHERE id = ?", (collateral_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no collateral {collateral_id}")
    rows = conn.execute(  # read model
        "SELECT id FROM valuation WHERE collateral_id = ? ORDER BY rowid", (collateral_id,)
    ).fetchall()
    return {"items": [{"valuation_id": row[0], **current_values(call, "valuation", row[0])} for row in rows]}


@operation(
    "valuations.evaluators",
    "GET",
    "/collateral/{collateral_id}/evaluators",
    summary="List the parties that can be the evaluator of one collateral",
)
def list_evaluators(call: Call) -> dict:
    """Result: `{"items": [{"party_id", "legal_name"}]}`, sorted by name. A party is in the list when it has the
    party role `evaluator` on an application. It has no other part in the application of this collateral, and it does
    not own the collateral. 404 for an unknown collateral."""
    collateral_id = call.path["collateral_id"]
    conn = call.rt.conn
    if conn.execute("SELECT 1 FROM collateral WHERE id = ?", (collateral_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no collateral {collateral_id}")
    links = conn.execute("SELECT id, party_id FROM application_party ORDER BY rowid").fetchall()  # read model
    parties = {
        link["party_id"]
        for link in links
        if current_values(call, "application_party", link["id"]).get("role") == valuation_service.EVALUATOR
    }
    items = [
        {"party_id": party_id, "legal_name": current_values(call, "party", party_id).get("legal_name") or "Party"}
        for party_id in parties
        if not valuation_service.has_other_role(call.rt, collateral_id, party_id)
    ]
    return {"items": sorted(items, key=lambda item: (item["legal_name"], item["party_id"]))}
