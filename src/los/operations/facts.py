"""Fact operations: read the facts of one entity row, record facts with their source, read the history.

Specification Part II sections 0.4 and 3.3. The rules of the fact pattern are in `los.facts` and
`los.services.facts`; an operation here only reads the call and calls them.
"""

from __future__ import annotations

from typing import Any

from los.errors import FactError
from los.facts import Fact
from los.operations.registry import Call, NotFound, operation
from los.services import facts as fact_service
from los.types import UNKNOWN, decode

_PROVENANCE = (
    "source",
    "as_of_date",
    "verification_status",
    "collected_by",
    "collected_at",
    "supporting_document_id",
    "changed_by",
    "change_reason",
    "superseded_at",
)


def _target(call: Call) -> tuple[str, str]:
    """Return `(entity, entity_id)`. 404 for an unknown entity, a restricted entity or an absent row."""
    entity, entity_id = call.path["entity"], call.path["entity_id"]
    try:
        definition = call.rt.catalog.entity(entity)
    except KeyError:
        raise NotFound(f"there is no entity {entity}") from None
    if definition.restricted:
        raise NotFound(f"there is no entity {entity}")  # restricted data has no facts here
    row = call.rt.conn.execute(f'SELECT 1 FROM "{entity}" WHERE id = ?', (entity_id,)).fetchone()  # read model
    if row is None:
        raise NotFound(f"there is no {entity} {entity_id}")
    return entity, entity_id


def _shape(fact: Fact) -> dict[str, Any]:
    shaped: dict[str, Any] = {"attribute": fact.attribute, "value": fact.value, "fact_id": fact.fact_id}
    shaped.update({key: getattr(fact, key) for key in _PROVENANCE})
    return shaped


@operation(
    "facts.get", "GET", "/entities/{entity}/{entity_id}/facts", summary="Get the current facts of one entity row"
)
def get_facts(call: Call) -> dict:
    """Result: `{"entity", "entity_id", "facts": {attribute: {"attribute", "value" (text), "fact_id", "source",
    "as_of_date", "verification_status", "collected_by", "collected_at", "supporting_document_id", "changed_by",
    "change_reason", "superseded_at"}}}`. 404 for an unknown or restricted entity."""
    entity, entity_id = _target(call)
    current = call.rt.store.current(entity, entity_id)
    return {"entity": entity, "entity_id": entity_id, "facts": {name: _shape(fact) for name, fact in current.items()}}


@operation(
    "facts.record",
    "POST",
    "/entities/{entity}/{entity_id}/facts",
    summary="Record facts of one entity row with their source",
    body={
        "values": "Object",
        "source": "Code",
        "as_of_date": "Date?",
        "verification_status": "Code?",
        "supporting_document_id": "Id?",
        "change_reason": "Text?",
    },
)
def record_facts(call: Call) -> dict:
    """Result: `{"ok": true, "facts": {attribute: <fact as in facts.get>}}` for the values that were sent.

    `values` maps an attribute to text. An empty text means no change. 422 `invalid_fact` (nothing written) for a
    value that does not decode, an unknown attribute, a derived attribute (class D) or a changed value with no
    `change_reason`. 404 for an unknown or restricted entity.
    """
    entity, entity_id = _target(call)
    body = call.body
    decoded: dict[str, Any] = {}
    for attribute, text in body["values"].items():
        where = f"{entity}.{attribute}"
        try:
            attr = call.rt.catalog.attribute(entity, attribute)
        except KeyError:
            raise FactError(f"The attribute '{where}' does not exist.") from None
        if attr.obligation_class == "D":
            raise FactError(f"{where} is derived by a rule. It can not be recorded here.", spec_ids=("F-3",))
        if not isinstance(text, str):
            raise FactError(f"{where}: send the value as text.")
        if text.strip() == "":
            continue
        try:
            decoded[attribute] = text if text == UNKNOWN else decode(text, attr.type)
        except FactError as error:
            raise FactError(f"{where}: {error.message}") from None
    options = {key: body[key] for key in ("as_of_date", "verification_status", "supporting_document_id") if key in body}
    facts = fact_service.record_facts(
        call.rt,
        entity,
        entity_id,
        decoded,
        by=call.user["user_id"],
        source=body["source"],
        change_reason=body.get("change_reason"),
        **options,
    )
    return {"ok": True, "facts": {fact.attribute: _shape(fact) for fact in facts}}


@operation(
    "facts.history",
    "GET",
    "/entities/{entity}/{entity_id}/facts/{attribute}/history",
    summary="Get each version of one fact, oldest first",
)
def get_history(call: Call) -> dict:
    """Result: `{"items": [<fact as in facts.get>]}`, oldest first. 404 for an unknown attribute or entity."""
    entity, entity_id = _target(call)
    try:
        call.rt.catalog.attribute(entity, call.path["attribute"])
    except KeyError:
        raise NotFound(f"there is no attribute {entity}.{call.path['attribute']}") from None
    versions = fact_service.fact_history(call.rt, entity, entity_id, call.path["attribute"])
    return {"items": [_shape(fact) for fact in versions]}
