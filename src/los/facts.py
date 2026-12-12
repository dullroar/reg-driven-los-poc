"""The fact store: every collected or derived value, with its source. A value is never overwritten.

Specification Part II section 0.4 and architecture section 7. A change writes a new row and closes the
old row in one transaction. The store knows nothing about rules: a rule engine adds a listener.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from los.catalog import Attribute, Catalog
from los.clock import Clock
from los.db.connection import transaction
from los.db.views import quote_identifier
from los.errors import FactError, RestrictedError
from los.flood_facts import validate_flood_fact
from los.spec import implements
from los.types import UNKNOWN, decode, encode

SOURCES = ("applicant_stated", "document", "third_party", "system_derived", "staff_observed", "seed")
DERIVED_SOURCE = "system_derived"

_COLUMNS = (
    "fact_id, entity, entity_id, attribute, value, as_of_date, source, collected_at, collected_by, "
    "verification_status, supporting_document_id, superseded_at, changed_by, change_reason"
)


@dataclass(frozen=True)
class Fact:
    """One version of one value. `value` is decoded; the text `Unknown` stands for an unknown value."""

    fact_id: int
    entity: str
    entity_id: str
    attribute: str
    value: Any
    as_of_date: str | None
    source: str
    collected_at: str
    collected_by: str
    verification_status: str
    supporting_document_id: str | None
    superseded_at: str | None
    changed_by: str | None
    change_reason: str | None


Listener = Callable[["Fact | None", "Fact"], None]


@implements("F-1", "F-2", "029", "211", "212")
class FactStore:
    """Read and write facts. `listeners` get `(old_fact_or_None, new_fact)` after each committed change."""

    def __init__(self, conn: sqlite3.Connection, catalog: Catalog, clock: Clock) -> None:
        self.conn = conn
        self.catalog = catalog
        self.clock = clock
        self.listeners: list[Listener] = []

    # -- checks -----------------------------------------------------------------------------------

    def _check_entity(self, entity: str, restricted_ok: bool) -> None:
        try:
            definition = self.catalog.entity(entity)
        except KeyError:
            raise FactError(f"The entity '{entity}' does not exist.") from None
        if definition.restricted and not restricted_ok:
            raise RestrictedError(f"The entity '{entity}' holds restricted data.")

    def _attribute(self, entity: str, attribute: str) -> Attribute:
        try:
            return self.catalog.attribute(entity, attribute)
        except KeyError:
            raise FactError(f"The attribute '{entity}.{attribute}' does not exist.") from None

    def _encode(self, attr: Attribute, value: Any) -> str:
        """Return the text form of a value. Raise `FactError` when the catalog refuses it."""
        where = f"{attr.entity}.{attr.attribute}"
        if isinstance(value, str) and value == UNKNOWN:
            return UNKNOWN
        try:
            text = encode(value, attr.type)
        except FactError as error:
            raise FactError(f"{where}: {error.message}") from None
        if attr.type == "Code" and not self.catalog.has_code(attr.code_set, text):
            raise FactError(f"{where}: '{text}' is not a code of the code set {attr.code_set}.")
        return text

    def _row_to_fact(self, row: sqlite3.Row) -> Fact:
        attr = self.catalog.attribute(row["entity"], row["attribute"])
        raw = row["value"]
        value = UNKNOWN if raw == UNKNOWN else decode(raw, attr.type)
        return Fact(
            fact_id=row["fact_id"],
            entity=row["entity"],
            entity_id=row["entity_id"],
            attribute=row["attribute"],
            value=value,
            as_of_date=row["as_of_date"],
            source=row["source"],
            collected_at=row["collected_at"],
            collected_by=row["collected_by"],
            verification_status=row["verification_status"],
            supporting_document_id=row["supporting_document_id"],
            superseded_at=row["superseded_at"],
            changed_by=row["changed_by"],
            change_reason=row["change_reason"],
        )

    # -- reads ------------------------------------------------------------------------------------

    def get(self, entity: str, entity_id: str, attribute: str, *, restricted_ok: bool = False) -> Fact | None:
        """Return the current version of a fact, or `None` when the fact is absent."""
        self._check_entity(entity, restricted_ok)
        self._attribute(entity, attribute)
        row = self.conn.execute(
            f"SELECT {_COLUMNS} FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ? "
            "AND superseded_at IS NULL",
            (entity, entity_id, attribute),
        ).fetchone()
        return self._row_to_fact(row) if row else None

    def current(self, entity: str, entity_id: str, *, restricted_ok: bool = False) -> dict[str, Fact]:
        """Return the current facts of one entity row: `{attribute: Fact}`."""
        self._check_entity(entity, restricted_ok)
        rows = self.conn.execute(
            f"SELECT {_COLUMNS} FROM fact WHERE entity = ? AND entity_id = ? AND superseded_at IS NULL "
            "ORDER BY attribute",
            (entity, entity_id),
        ).fetchall()
        return {row["attribute"]: self._row_to_fact(row) for row in rows}

    def history(self, entity: str, entity_id: str, attribute: str, *, restricted_ok: bool = False) -> list[Fact]:
        """Return all versions of a fact, oldest first."""
        self._check_entity(entity, restricted_ok)
        self._attribute(entity, attribute)
        rows = self.conn.execute(
            f"SELECT {_COLUMNS} FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ? ORDER BY fact_id",
            (entity, entity_id, attribute),
        ).fetchall()
        return [self._row_to_fact(row) for row in rows]

    # -- write ------------------------------------------------------------------------------------

    def set(
        self,
        entity: str,
        entity_id: str,
        attribute: str,
        value: Any,
        *,
        source: str,
        collected_by: str,
        as_of_date: date | str | None = None,
        verification_status: str = "unverified",
        supporting_document_id: str | None = None,
        change_reason: str | None = None,
        restricted_ok: bool = False,
    ) -> Fact:
        """Store a value. Return the new `Fact`, or the current fact when the value is equal.

        Raise `FactError` for a value that the catalog refuses, `RestrictedError` for a restricted entity.
        """
        self._check_entity(entity, restricted_ok)
        attr = self._attribute(entity, attribute)
        if source not in SOURCES:
            raise FactError(f"The source '{source}' is not one of: {', '.join(SOURCES)}.")
        _derived_rule(attr, source)
        if not collected_by:
            raise FactError("Say who collected the value (collected_by).")
        if not entity_id:
            raise FactError("The entity id is empty.")
        as_of = as_of_date.isoformat() if isinstance(as_of_date, date) else as_of_date
        key_row = self.conn.execute(f"SELECT 1 FROM {quote_identifier(entity)} WHERE id = ?", (entity_id,)).fetchone()
        if key_row is None:
            raise FactError(f"The {entity} '{entity_id}' does not exist.")

        validate_flood_fact(self.conn, entity, entity_id, attribute, value)
        text = self._encode(attr, value)

        now = self.clock.now().isoformat()
        old: Fact | None
        with transaction(self.conn):
            old_row = self.conn.execute(
                f"SELECT {_COLUMNS} FROM fact WHERE entity = ? AND entity_id = ? AND attribute = ? "
                "AND superseded_at IS NULL",
                (entity, entity_id, attribute),
            ).fetchone()
            old = self._row_to_fact(old_row) if old_row else None
            if old_row is not None and old_row["value"] == text:
                return old  # type: ignore[return-value]
            if old_row is not None:
                if not change_reason:
                    raise FactError(f"{entity}.{attribute} has a value: give a reason for the change.")
                self.conn.execute(
                    "UPDATE fact SET superseded_at = ?, changed_by = ?, change_reason = ? WHERE fact_id = ?",
                    (now, collected_by, change_reason, old_row["fact_id"]),
                )
            cursor = self.conn.execute(
                "INSERT INTO fact (entity, entity_id, attribute, value, as_of_date, source, collected_at, "
                "collected_by, verification_status, supporting_document_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    entity,
                    entity_id,
                    attribute,
                    text,
                    as_of,
                    source,
                    now,
                    collected_by,
                    verification_status,
                    supporting_document_id,
                ),
            )
            new_row = self.conn.execute(
                f"SELECT {_COLUMNS} FROM fact WHERE fact_id = ?", (cursor.lastrowid,)
            ).fetchone()
            new = self._row_to_fact(new_row)
            if old_row is not None:
                old = self._row_to_fact(
                    self.conn.execute(
                        f"SELECT {_COLUMNS} FROM fact WHERE fact_id = ?", (old_row["fact_id"],)
                    ).fetchone()
                )
        self._notify(old, new)
        return new

    def _notify(self, old: Fact | None, new: Fact) -> None:
        """Call each listener after the commit. All listeners run; the first error rises at the end."""
        first_error: Exception | None = None
        for listener in list(self.listeners):
            try:
                listener(old, new)
            except Exception as error:  # noqa: BLE001 - the fact is stored; the error must still rise
                if first_error is None:
                    first_error = error
        if first_error is not None:
            raise first_error


@implements("F-3")
def _derived_rule(attr: Attribute, source: str) -> None:
    """A derived attribute (class D) takes only `system_derived`. A person can not key in a derived value."""
    if attr.obligation_class == "D" and source != DERIVED_SOURCE:
        raise FactError(
            f"{attr.entity}.{attr.attribute} is derived by a rule. It can not be keyed in (source '{source}').",
            spec_ids=("F-3",),
        )
