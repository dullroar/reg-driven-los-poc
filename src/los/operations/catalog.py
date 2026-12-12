"""Catalog operations: which entities, attributes and codes exist. A screen builds its forms from these answers.

Specification Part II sections 0.2 and 3 (the catalog is the data of the specification).
"""

from __future__ import annotations

from los.db.schema import parent_table
from los.operations.registry import Call, NotFound, operation
from los.risk_rating import nominal_class
from los.runtime import Runtime


def _entity(rt: Runtime, name: str):
    try:
        return rt.catalog.entity(name)
    except KeyError:
        raise NotFound(f"there is no entity {name}") from None


@operation("catalog.entities", "GET", "/catalog/entities", summary="List the entities of the catalog")
def list_entities(call: Call) -> dict:
    """Result: `{"items": [{"entity", "parents": [text], "children": [entity], "restricted": bool, "description"}]}`."""
    entities = call.rt.catalog.entities()
    names = {item.entity for item in entities}
    items = []
    for item in entities:
        # A child names its parent by a key column, for example `application_id` for `application`.
        children = [
            other.entity
            for other in entities
            if any(parent_table(column, names) == item.entity for column in other.parents)
        ]
        items.append(
            {
                "entity": item.entity,
                "parents": list(item.parents),
                "children": children,
                "restricted": item.restricted,
                "description": item.description,
            }
        )
    return {"items": items}


def _codes(rt: Runtime, code_set: str) -> list[dict]:
    return [{"code": value.code, "label": value.label} for value in rt.catalog.codes(code_set)]


@operation("catalog.entity", "GET", "/catalog/entities/{entity}", summary="Get the attributes of one entity")
def get_entity(call: Call) -> dict:
    """Result: `{"entity", "restricted", "parents", "attributes": [{"attribute", "label", "help", "type",
    "obligation_class", "code_set": text or null, "codes": [{"code", "label"}], "spec_ids": [text],
    "group": "first", "later" or "system"}]}`. The group says when an entry form asks for the attribute."""
    item = _entity(call.rt, call.path["entity"])
    attributes = []
    for attr in call.rt.catalog.attributes(item.entity):
        attributes.append(
            {
                "attribute": attr.attribute,
                "label": attr.label,
                "help": attr.help,
                "type": attr.type,
                "obligation_class": attr.obligation_class,
                "code_set": attr.code_set or None,
                "codes": _codes(call.rt, attr.code_set) if attr.code_set else [],
                "spec_ids": list(attr.spec_ids),
                "group": attr.group,
            }
        )
    return {
        "entity": item.entity,
        "restricted": item.restricted,
        "parents": list(item.parents),
        "attributes": attributes,
    }


@operation("catalog.code_set", "GET", "/catalog/code-sets/{code_set}", summary="List the codes of one code set")
def get_code_set(call: Call) -> dict:
    """Result: `{"code_set", "items": [{"code", "label"}]}`. 404 when the code set does not exist."""
    name = call.path["code_set"]
    try:
        items = _codes(call.rt, name)
    except KeyError:
        raise NotFound(f"there is no code set {name}") from None
    if name == "credit_decision.risk_rating":
        for item in items:
            item["nominal_class"] = (
                nominal_class(int(item["code"])) if item["code"].isascii() and item["code"].isdigit() else None
            )
    return {"code_set": name, "items": items}
