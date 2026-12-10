"""`DatabaseSource`: the `Source` of a rule context over the database.

It reads the fact table (through `FactStore`), the parent keys of the entity tables, `Params` and the
current determinations. A read of a restricted entity raises `RestrictedError`: no rule reads
monitoring information (MI-2).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from datetime import date
from typing import Any

from los.catalog import Catalog
from los.clock import default_clock
from los.db.views import quote_identifier
from los.errors import RestrictedError
from los.facts import FactStore
from los.params import Params
from los.rules import determinations
from los.rules.base import MissingFact, Result
from los.spec import implements

_PREFIXES = ("from_", "to_")


def _parent_name(column: str) -> str:
    """`application_id` gives `application`; `from_party_id` gives `from_party`."""
    return column[: -len("_id")]


def _parent_entity(column: str) -> str:
    name = _parent_name(column)
    for prefix in _PREFIXES:
        if name.startswith(prefix):
            return name[len(prefix) :]
    return name


@implements("MI-2")
class DatabaseSource:
    """Implements the `Source` protocol of `los.rules.base`."""

    def __init__(self, conn: sqlite3.Connection, catalog: Catalog, params: Params) -> None:
        self.conn = conn
        self.catalog = catalog
        self.params = params
        self.facts = FactStore(conn, catalog, default_clock())

    def _check(self, entity: str) -> None:
        if self.catalog.entity(entity).restricted:
            raise RestrictedError(f"The entity '{entity}' holds restricted data. No rule reads it (MI-2).")

    def fact(self, entity: str, entity_id: str, attribute: str) -> tuple[Any, str] | None:
        self._check(entity)
        found = self.facts.get(entity, entity_id, attribute)
        return (found.value, str(found.fact_id)) if found else None

    def documented_request_fact(self, request_id: str, attribute: str, version: str, value: dict) -> bool:
        """Verify documentary attestation provenance, not the contents of the document."""
        self._check("credit_request")
        fact = self.facts.get("credit_request", request_id, attribute)
        if not fact or str(fact.fact_id) != version or fact.value != value or fact.source != "document":
            return False
        application = self.parent("credit_request", request_id, "application")
        return (
            application is not None
            and value.get("application_id") == application
            and fact.as_of_date == value.get("as_of_date")
            and fact.collected_by == value.get("attested_by")
            and fact.supporting_document_id is not None
            and fact.supporting_document_id == value.get("document_id")
        )

    def children(self, parent_entity: str, parent_id: str, child_entity: str) -> Sequence[str]:
        self._check(parent_entity)
        self._check(child_entity)
        if parent_entity == "party" and child_entity == "credit_enhancement":
            rows = self.conn.execute(
                "SELECT enhancement_id, credit_request_id, provider_party_id, protected_party_id "
                "FROM credit_guarantee_scope WHERE provider_party_id = ? ORDER BY enhancement_id",
                (parent_id,),
            ).fetchall()
            for eid, request_id, provider_id, protected_id in rows:
                provider = self.fact("credit_enhancement", eid, "provider_party_id")
                protected = self.fact("credit_enhancement", eid, "protected_party_id")
                if (
                    self.parent("credit_enhancement", eid, "credit_request") != request_id
                    or provider is None
                    or provider[0] != provider_id
                    or protected is None
                    or protected[0] != protected_id
                ):
                    raise MissingFact("credit_enhancement", eid, "scope")
            return [row[0] for row in rows]
        columns = [
            column for column in self.catalog.entity(child_entity).parents if _parent_entity(column) == parent_entity
        ]
        if not columns:
            return []
        where = " OR ".join(f"{quote_identifier(column)} = ?" for column in columns)
        rows = self.conn.execute(
            f"SELECT id FROM {quote_identifier(child_entity)} WHERE {where} ORDER BY id", (parent_id,) * len(columns)
        ).fetchall()
        return [row["id"] for row in rows]

    def parent(self, entity: str, entity_id: str, parent_entity: str) -> str | None:
        self._check(entity)
        for column in self.catalog.entity(entity).parents:
            if _parent_name(column) == parent_entity:
                row = self.conn.execute(
                    f"SELECT {quote_identifier(column)} FROM {quote_identifier(entity)} WHERE id = ?", (entity_id,)
                ).fetchone()
                return row[0] if row else None
        return None

    def reclassification_event(self, request_id: str, record_id: str) -> dict[str, str] | None:
        """Find an event tied to an actual earlier HVCRE determination of this request."""
        import json

        rows = self.conn.execute(
            "SELECT e.event_id, e.payload, e.occurred_at, e.recorded_at, e.recorded_by "
            "FROM event e JOIN credit_request r ON r.application_id=e.application_id "
            "WHERE r.id=? AND e.event_type='EV-20' ORDER BY e.event_id DESC",
            (request_id,),
        ).fetchall()
        for row in rows:
            try:
                payload = json.loads(row["payload"])
                if (
                    not isinstance(payload, dict)
                    or payload.get("credit_request_id") != request_id
                    or payload.get("reclassification_id") != record_id
                ):
                    continue
                prior = str(payload["prior_determination_id"])
            except (TypeError, ValueError, KeyError):
                continue
            prior_row = self.conn.execute(
                "SELECT evaluated_at FROM determination WHERE determination_id=? AND rule_id='AR-19' "
                "AND subject_id=? AND subject_entity='credit_request' AND outcome='hvcre'",
                (prior, request_id),
            ).fetchone()
            if prior_row is None:
                continue
            try:
                from datetime import datetime

                occurred = datetime.fromisoformat(row["occurred_at"])
                recorded = datetime.fromisoformat(row["recorded_at"])
                evaluated = datetime.fromisoformat(prior_row[0])
                if not all(value.tzinfo is not None for value in (occurred, recorded, evaluated)):
                    continue
                if evaluated > occurred or occurred > recorded:
                    continue
            except (ValueError, TypeError):
                continue
            return {
                "event_id": str(row["event_id"]),
                "prior_determination_id": prior,
                "occurred_at": row["occurred_at"],
                "recorded_at": row["recorded_at"],
                "recorded_by": row["recorded_by"],
            }
        return None

    def param(self, name: str, as_of: date) -> tuple[Any, str] | None:
        found = self.params.get(name, as_of)
        if found is None:
            return None
        value, version = found
        prefix = "annual:" if name.count(".") == 2 else ""
        return value, f"{prefix}{version}"

    def outcome(self, rule_id: str, subject_id: str) -> Result | None:
        determination = determinations.current(self.conn, rule_id, subject_id)
        if determination is None:
            return None
        effective = determinations.effective_outcome(self.conn, rule_id, subject_id)
        return determination.to_result(effective)
