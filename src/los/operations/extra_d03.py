"""Extra operation for the application screens: the valuations of one collateral.

`applications.get` does not list valuations. The screen needs their IDs to complete a valuation or to
mark one as relied on. Specification Part II section 3.5 (`VALUATION`).
"""

from __future__ import annotations

from los.operations.applications import current_values
from los.operations.registry import Call, NotFound, operation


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
        "SELECT id FROM valuation WHERE collateral_id = ? ORDER BY id", (collateral_id,)
    ).fetchall()
    return {"items": [{"valuation_id": row[0], **current_values(call, "valuation", row[0])} for row in rows]}
