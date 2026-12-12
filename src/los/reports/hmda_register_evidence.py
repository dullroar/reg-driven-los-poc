"""Collect the exact sources selected while a register row is built."""

from __future__ import annotations

from datetime import date
from typing import Any

from los.rules import determinations
from los.runtime import Runtime
from los.types import UNKNOWN

Source = dict[str, str | int]


def field_values(row: dict[str, Any]) -> dict[str, Any]:
    """The exact keys of the stored row that can have individual provenance."""
    values = {field: value for field, value in row.items() if field not in {"fig_values", "monitoring"}}
    fig = row.get("fig_values", {})
    monitoring = row.get("monitoring", {})
    if not isinstance(fig, dict) or not isinstance(monitoring, dict):
        raise ValueError("The stored register has invalid field groups.")
    for position, cell in fig.items():
        if not isinstance(cell, (list, tuple)) or len(cell) != 2:
            raise ValueError("The stored register has an invalid FIG field.")
        values[f"fig:{position}"] = cell[0]
    for party_id, attributes in monitoring.items():
        if not isinstance(attributes, dict):
            raise ValueError("The stored register has an invalid monitoring group.")
        for attribute, value in attributes.items():
            values[f"monitoring:{party_id}:{attribute}"] = value
    return values


class Evidence:
    """A field-specific set of version IDs and explicit non-versioned bases."""

    def __init__(self) -> None:
        self._fields: dict[str, list[Source]] = {}

    def add(self, field: str, kind: str, id: str | int, *, name: str | None = None) -> None:
        item: Source = {"kind": kind, "id": id}
        if name is not None:
            item["name"] = name
        sources = self._fields.setdefault(field, [])
        if item not in sources:
            sources.append(item)

    def source(self) -> dict[str, list[Source]]:
        return {field: [dict(item) for item in items] for field, items in self._fields.items()}

    def close(self, row: dict[str, Any]) -> None:
        """Record missing values without inventing provenance for a populated field."""
        for field, value in field_values(row).items():
            if field not in self._fields and (value is None or value == ""):
                self.add(field, "missing", "No source value is recorded.")

    def include(self, field: str, *from_fields: str) -> None:
        """Attach inputs already read for another field without querying them again."""
        for key in from_fields:
            for item in self._fields.get(key, ()):
                name = item.get("name")
                self.add(field, str(item["kind"]), item["id"], name=str(name) if name is not None else None)

    def fact(self, rt: Runtime, entity: str, entity_id: str, attribute: str, *fields: str) -> Any:
        """Return the same effective value as an ordinary register fact read and record its version."""
        version = rt.store.get(entity, entity_id, attribute)
        for field in fields:
            if version is None:
                self.add(field, "missing", f"{entity}:{entity_id}:{attribute}")
            else:
                self.add(field, "fact", version.fact_id)
        return None if version is None or version.value == UNKNOWN else version.value

    def parameter(self, rt: Runtime, name: str, on: date | str, *fields: str) -> tuple[Any, int | str] | None:
        found = rt.params.get(name, on)
        for field in fields:
            if found is None:
                self.add(field, "missing", f"parameter:{name}")
            else:
                self.add(field, "parameter", found[1], name=name)
        return found

    def determination(
        self, rt: Runtime, rule_id: str, subject_id: str, *fields: str
    ) -> determinations.Determination | None:
        found = determinations.current(rt.conn, rule_id, subject_id)
        for field in fields:
            if found is None:
                self.add(field, "missing", f"determination:{rule_id}:{subject_id}")
            else:
                self.add(field, "determination", found.determination_id, name=rule_id)
        return found

    def effective_outcome(self, rt: Runtime, rule_id: str, subject_id: str, *fields: str) -> str | None:
        found = self.determination(rt, rule_id, subject_id, *fields)
        if found is None:
            return None
        approved = determinations.approved_override_of(rt.conn, found.determination_id)
        if approved is not None:
            for field in fields:
                self.add(field, "override", approved["override_id"], name=rule_id)
        return approved["outcome"] if approved is not None else found.outcome
