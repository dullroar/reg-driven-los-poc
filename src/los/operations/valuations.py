"""Valuation operations: order a valuation of a collateral, complete it, and mark the one that the decision relies on.

Specification Part II section 3.5 (`VALUATION`). An operation here reads the call and calls one service function.
"""

from __future__ import annotations

from los.errors import ControlError
from los.operations.applications import current_values, decode_values
from los.operations.registry import Call, NotFound, operation
from los.services import valuation as valuation_service
from los.spec import implements

# The kinds that are not the work of an evaluator. Each other kind is.
DATA_ENTRY_KINDS = frozenset({"applicant_estimate", "purchase_price", "avm"})


def _exists(call: Call, entity: str, entity_id: str) -> None:
    if call.rt.conn.execute(f'SELECT 1 FROM "{entity}" WHERE id = ?', (entity_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no {entity} {entity_id}")


@implements("IC-2")
def _check_completer(call: Call, valuation_id: str, facts: dict) -> None:
    """Refuse a user who may not complete this valuation. The stored kind and the new kind both count."""
    stored = current_values(call, "valuation", valuation_id)
    kinds = {kind for kind in (stored.get("valuation_kind"), facts.get("valuation_kind")) if kind}
    roles = set(call.user["roles"])
    if kinds and kinds <= DATA_ENTRY_KINDS:
        if roles & {"loan_officer", "customer_service_rep"}:
            return
        raise ControlError(
            "A loan officer or a customer service representative completes this kind of valuation.",
            spec_ids=("IC-2",),
        )
    evaluator = stored.get("evaluator_party_id")
    is_evaluator = evaluator is not None and call.user["party_id"] == evaluator
    if "appraiser" in roles and is_evaluator and facts.get("evaluator_party_id", evaluator) == evaluator:
        return
    raise ControlError("Only the appraiser who is the evaluator of the order completes it.", spec_ids=("IC-2",))


@operation(
    "valuations.order",
    "POST",
    "/collateral/{collateral_id}/valuations",
    summary="Order a valuation of a collateral",
    roles=("loan_officer", "customer_service_rep"),
    body={"evaluator_party_id": "Id"},
)
def order_valuation(call: Call) -> dict:
    """Result: `{"ok": true, "valuation_id"}`. 404 for an unknown collateral. 422 `invalid_fact` for a collateral
    that no application holds or an evaluator that is not a party."""
    collateral_id = call.path["collateral_id"]
    _exists(call, "collateral", collateral_id)
    valuation_id = valuation_service.order_valuation(
        call.rt, collateral_id, by=call.user["user_id"], evaluator_party_id=call.body["evaluator_party_id"]
    )
    return {"ok": True, "valuation_id": valuation_id}


@operation(
    "valuations.complete",
    "POST",
    "/valuations/{valuation_id}/complete",
    summary="Store the result of a valuation",
    roles=("appraiser", "loan_officer", "customer_service_rep"),
    body={"facts": "Object"},
)
def complete_valuation(call: Call) -> dict:
    """Result: `{"ok": true, "valuation_id"}`. `facts` has the attributes of `valuation` as text (for example
    `value`). `completed_at` is the clock time unless `facts` has it. 404 for an unknown valuation. 422
    `invalid_fact` for a value that the catalog refuses. 403 `control`: only the appraiser who is the evaluator of
    the order completes a valuation of the kind `appraisal` or `valuation`, or one with no kind. Only the loan officer
    and the customer service representative complete the other kinds."""
    valuation_id = call.path["valuation_id"]
    _exists(call, "valuation", valuation_id)
    facts = decode_values(call, "valuation", call.body["facts"])
    _check_completer(call, valuation_id, facts)
    valuation_service.complete_valuation(call.rt, valuation_id, facts, by=call.user["user_id"])
    return {"ok": True, "valuation_id": valuation_id}


@operation(
    "valuations.rely_on",
    "POST",
    "/valuations/{valuation_id}/rely-on",
    summary="Mark the valuation that the decision relies on",
    roles=("underwriter", "approver"),
    body={},
)
def rely_on_valuation(call: Call) -> dict:
    """Result: `{"ok": true, "valuation_id"}`. The other valuations of the collateral are no longer relied on.
    404 for an unknown valuation."""
    valuation_id = call.path["valuation_id"]
    _exists(call, "valuation", valuation_id)
    valuation_service.mark_relied_on(call.rt, valuation_id, by=call.user["user_id"])
    return {"ok": True, "valuation_id": valuation_id}
