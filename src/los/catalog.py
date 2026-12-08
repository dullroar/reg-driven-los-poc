"""The catalog: the data definitions of the specification, loaded from CSV files.

The catalog is the specification as data. Storage, forms, validation and traceability read it.
It has three parts: the entities, the attributes of each entity and the code sets.

Files (in the reference directory, `data/reference/`):

- `entities.csv`, `attributes.csv`, `code_sets.csv`;
- every file of `attributes.d/` and `code_sets.d/` (a later step adds its own file there; a folder can be absent);
- `form_groups.csv` (can be absent): when an entry form asks for an attribute. The group is `first` (asked when
  the row is made), `later` (asked at a later stage) or `system` (the product sets it; a form never asks for it).
  An attribute with no row is `later`.

Each attribute row carries its specification IDs in the `spec_id` column.
"""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass, replace
from pathlib import Path

TYPES = frozenset(
    "Id Code Money Rate Ratio Int Year Decimal Date Timestamp Tri Bool Text Record".split(),
)
CLASSES = frozenset("MEDO")
GROUPS = ("first", "later", "system")

_ENTITY_COLUMNS = ["entity", "parents", "spec_section", "restricted", "description"]
_ATTRIBUTE_COLUMNS = [
    "entity",
    "attribute",
    "type",
    "code_set",
    "obligation_class",
    "spec_id",
    "spec_section",
    "label",
    "help",
]
_CODE_COLUMNS = ["code_set", "code", "label", "external_scheme", "external_code", "sort_order", "spec_section"]
_GROUP_COLUMNS = ["entity", "attribute", "group"]


class CatalogError(ValueError):
    """A catalog file is wrong. The message names the file and the row."""


@dataclass(frozen=True)
class Entity:
    entity: str
    parents: tuple[str, ...]
    spec_section: str
    restricted: bool
    description: str


@dataclass(frozen=True)
class Attribute:
    entity: str
    attribute: str
    type: str
    code_set: str
    obligation_class: str
    spec_ids: tuple[str, ...]
    spec_section: str
    label: str
    help: str
    group: str = "later"


@dataclass(frozen=True)
class CodeValue:
    code_set: str
    code: str
    label: str
    external_scheme: str
    external_code: str
    sort_order: int
    spec_section: str


def _rows(path: Path, columns: list[str]) -> Iterator[tuple[str, dict[str, str]]]:
    """Yield (place, row) for each row of a CSV file. The place is `file:line` for messages."""
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if list(reader.fieldnames or []) != columns:
            raise CatalogError(f"{path.name}: the columns must be {','.join(columns)}")
        for row in reader:
            yield f"{path.name}:{reader.line_num}", row


def _files(reference_dir: Path, name: str, folder: str) -> list[Path]:
    main = reference_dir / name
    if not main.is_file():
        raise CatalogError(f"{main}: the file is missing")
    extra = reference_dir / folder
    return [main] + (sorted(extra.glob("*.csv")) if extra.is_dir() else [])


class Catalog:
    """Read-only view of the entities, the attributes and the code sets."""

    def __init__(
        self,
        entities: list[Entity],
        attributes: list[Attribute],
        code_values: list[CodeValue],
    ) -> None:
        self._entities = {e.entity: e for e in entities}
        self._attributes: dict[str, dict[str, Attribute]] = {name: {} for name in self._entities}
        for attribute in attributes:
            self._attributes[attribute.entity][attribute.attribute] = attribute
        self._codes: dict[str, dict[str, CodeValue]] = {}
        for value in sorted(code_values, key=lambda v: (v.code_set, v.sort_order)):
            self._codes.setdefault(value.code_set, {})[value.code] = value

    def entities(self) -> list[Entity]:
        return list(self._entities.values())

    def entity(self, name: str) -> Entity:
        try:
            return self._entities[name]
        except KeyError:
            raise KeyError(f"unknown entity: {name}") from None

    def attributes(self, entity: str) -> list[Attribute]:
        self.entity(entity)
        return list(self._attributes[entity].values())

    def attribute(self, entity: str, name: str) -> Attribute:
        self.entity(entity)
        try:
            return self._attributes[entity][name]
        except KeyError:
            raise KeyError(f"unknown attribute: {entity}.{name}") from None

    def code_sets(self) -> list[str]:
        return list(self._codes)

    def codes(self, code_set: str) -> list[CodeValue]:
        try:
            return list(self._codes[code_set].values())
        except KeyError:
            raise KeyError(f"unknown code set: {code_set}") from None

    def has_code(self, code_set: str, code: str) -> bool:
        return code in self._codes.get(code_set, {})


def _form_groups(reference: Path, known: set[tuple[str, str]]) -> dict[tuple[str, str], str]:
    path = reference / "form_groups.csv"
    groups: dict[tuple[str, str], str] = {}
    if not path.is_file():
        return groups
    for place, row in _rows(path, _GROUP_COLUMNS):
        key = (row["entity"], row["attribute"])
        where = f"{place}: {row['entity']}.{row['attribute']}"
        if key not in known:
            raise CatalogError(f"{where}: unknown attribute")
        if key in groups:
            raise CatalogError(f"{where}: defined two times")
        if row["group"] not in GROUPS:
            raise CatalogError(f"{where}: the group must be first, later or system (got {row['group']!r})")
        groups[key] = row["group"]
    return groups


def load_catalog(reference_dir: Path | str) -> Catalog:
    """Read the catalog files of `reference_dir`. Raise `CatalogError` for a bad row."""
    reference = Path(reference_dir)

    entities: list[Entity] = []
    for path in _files(reference, "entities.csv", "entities.d"):
        for place, row in _rows(path, _ENTITY_COLUMNS):
            if any(e.entity == row["entity"] for e in entities):
                raise CatalogError(f"{place}: the entity {row['entity']} is defined two times")
            entities.append(
                Entity(
                    entity=row["entity"],
                    parents=tuple(row["parents"].split()),
                    spec_section=row["spec_section"],
                    restricted=row["restricted"] == "Y",
                    description=row["description"],
                )
            )
    entity_names = {e.entity for e in entities}

    code_values: list[CodeValue] = []
    seen_codes: set[tuple[str, str]] = set()
    for path in _files(reference, "code_sets.csv", "code_sets.d"):
        for place, row in _rows(path, _CODE_COLUMNS):
            key = (row["code_set"], row["code"])
            if key in seen_codes:
                raise CatalogError(f"{place}: the code {row['code']} is defined two times in {row['code_set']}")
            seen_codes.add(key)
            try:
                order = int(row["sort_order"] or 0)
            except ValueError:
                raise CatalogError(f"{place}: sort_order must be a whole number") from None
            code_values.append(
                CodeValue(
                    code_set=row["code_set"],
                    code=row["code"],
                    label=row["label"],
                    external_scheme=row["external_scheme"],
                    external_code=row["external_code"],
                    sort_order=order,
                    spec_section=row["spec_section"],
                )
            )
    known_sets = {v.code_set for v in code_values}

    attributes: list[Attribute] = []
    seen: set[tuple[str, str]] = set()
    for path in _files(reference, "attributes.csv", "attributes.d"):
        for place, row in _rows(path, _ATTRIBUTE_COLUMNS):
            where = f"{place}: {row['entity']}.{row['attribute']}"
            if row["entity"] not in entity_names:
                raise CatalogError(f"{where}: unknown entity")
            if (row["entity"], row["attribute"]) in seen:
                raise CatalogError(f"{where}: defined two times")
            seen.add((row["entity"], row["attribute"]))
            if row["type"] not in TYPES:
                raise CatalogError(f"{where}: unknown type {row['type']}")
            if row["obligation_class"] not in CLASSES:
                raise CatalogError(f"{where}: the class must be M, E, D or O (got {row['obligation_class']!r})")
            if row["type"] == "Code":
                if not row["code_set"]:
                    raise CatalogError(f"{where}: a Code attribute needs a code set")
                if row["code_set"] not in known_sets:
                    raise CatalogError(f"{where}: unknown code set {row['code_set']}")
            attributes.append(
                Attribute(
                    entity=row["entity"],
                    attribute=row["attribute"],
                    type=row["type"],
                    code_set=row["code_set"],
                    obligation_class=row["obligation_class"],
                    spec_ids=tuple(row["spec_id"].split()),
                    spec_section=row["spec_section"],
                    label=row["label"],
                    help=row["help"],
                )
            )
    groups = _form_groups(reference, seen)
    attributes = [replace(a, group=groups.get((a.entity, a.attribute), a.group)) for a in attributes]
    return Catalog(entities, attributes, code_values)
