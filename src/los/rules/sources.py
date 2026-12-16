"""`DatabaseSource`: the `Source` of a rule context over the database.

It reads the fact table (through `FactStore`), the parent keys of the entity tables, `Params` and the
current determinations. A read of a restricted entity raises `RestrictedError`: no rule reads
monitoring information (MI-2).
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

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

    def matched_release(self) -> str | None:
        from los.params import release_evidence

        bundle, status, _ = release_evidence(self.conn, [])
        return bundle if status == "matched" else None

    def binding_status(self) -> str:
        """A missing binding is historical; an existing unverifiable binding requires review."""
        try:
            if self.conn.execute("SELECT 1 FROM rdd_binding WHERE singleton = 1").fetchone() is None:
                return "legacy"
            return "matched" if self.matched_release() else "review"
        except (sqlite3.Error, OSError, ValueError, TypeError, KeyError):
            return "review"

    def setting(self, key: str, as_of: date, *, unit: str, selector: str, value_type: str):
        """Return the dated row only from the release bound to this database."""
        from los.suite_data import read_los_setting

        return read_los_setting(self.conn, key, as_of, unit=unit, selector=selector, value_type=value_type)

    def approved_local_parameter(self, name: str, as_of: date, baseline):
        """Check the local IC-7 version against the bound release and approval record."""
        from los.suite_data import select_approved_local_parameter

        return select_approved_local_parameter(
            self.conn, name=name, as_of=as_of, baseline=baseline, observed_at=self.params.clock.now()
        )

    def policy_adoption(self, key: str, as_of: date, *, unit: str, selector: str, value_type: str):
        """Return a checked adoption state for one LOS lender-policy schedule."""
        from los.suite_data import read_los_policy_adoption

        return read_los_policy_adoption(self.conn, key, as_of, unit=unit, selector=selector, value_type=value_type)

    def national_baseline_status(self, name: str, rate_date: date, read: dict) -> str:
        """Compare the selected annual row and source with the bound release."""
        from los.params import release_evidence

        if self.conn.execute("SELECT 1 FROM rdd_binding WHERE singleton = 1").fetchone() is None:
            return "legacy"
        try:
            table, year, key = name.split(".")
            if (
                table != "conforming_limit"
                or key != "baseline_1_unit"
                or year != str(rate_date.year)
                or read.get("as_of") != rate_date.isoformat()
            ):
                return "review"
            _, status, evidence = release_evidence(self.conn, [read])
            if status != "matched" or len(evidence) != 1:
                return "review"
            local, released = evidence[0]["local"], evidence[0]["release"]
            fields = ("table_name", "year", "key", "value", "source")
            if not local or not released or any(str(local[field]) != str(released[field]) for field in fields):
                return "review"
            return "matched"
        except (KeyError, TypeError, ValueError):
            return "review"

    def hpml_apor_matches(self, rate_type, months, rate_date, term, table_date, apor) -> bool:
        rows = self.conn.execute(
            "SELECT DISTINCT term_years FROM apor WHERE rate_type = ? AND table_date <= ?",
            (rate_type, rate_date.isoformat()),
        ).fetchall()
        if not rows or type(months) is not int or months <= 0:
            return False
        closest = min((row[0] for row in rows), key=lambda t: (abs(12 * t - months), -t))
        row = self.conn.execute(
            "SELECT apor, table_date FROM apor WHERE rate_type = ? AND term_years = ? AND table_date <= ? "
            "ORDER BY table_date DESC LIMIT 1",
            (rate_type, closest, rate_date.isoformat()),
        ).fetchone()
        try:
            return bool(
                row and term == closest and table_date.isoformat() == row[1] and Decimal(str(apor)) == Decimal(row[0])
            )
        except (InvalidOperation, TypeError, ValueError):
            return False

    def fact(self, entity: str, entity_id: str, attribute: str) -> tuple[Any, str] | None:
        self._check(entity)
        found = self.facts.get(entity, entity_id, attribute)
        return (found.value, str(found.fact_id)) if found else None

    def mla_draft_events(self, app: str, request: str, as_of: date) -> list[dict]:
        """Read current-day fictional source events; never used as legal safe-harbor proof."""
        rows = self.conn.execute(
            "SELECT event_id,event_type,occurred_at,payload,evidence_document_ids FROM event "
            "WHERE application_id=? AND event_type IN "
            "('mla_check_attested_draft','mla_transaction_attested_draft',"
            "'mla_fictional_bureau_indicator','mla_own_status_attested_draft','mla_purchase_attested_draft',"
            "'mla_spouse_status_attested_draft','mla_mapr_attested_draft') "
            "ORDER BY event_id",
            (app,),
        ).fetchall()
        out = []
        for row in rows:
            try:
                when = datetime.fromisoformat(row["occurred_at"])
                payload = json.loads(row["payload"])
                docs = json.loads(row["evidence_document_ids"])
                if (
                    when.tzinfo is None
                    or when.astimezone(ZoneInfo("America/Chicago")).date() != as_of
                    or payload.get("credit_request_id") != request
                    or (not docs and row["event_type"] != "mla_fictional_bureau_indicator")
                ):
                    continue
                if row["event_type"] == "mla_transaction_attested_draft" and payload.get("purpose") == "personal_loan":
                    agreement = payload.get("written_agreement_document_id")
                    title = payload.get("title_evidence_document_id")
                    if not isinstance(agreement, str) or agreement not in docs:
                        continue
                    if payload.get("secured_object"):
                        if not isinstance(title, str) or title not in docs or title == agreement or title == docs[0]:
                            continue
                        title_type = self.facts.get("document", title, "document_type")
                        if (
                            title_type is None
                            or title_type.value != "title_evidence"
                            or title_type.fact_id != payload.get("title_document_type_fact_id")
                        ):
                            continue
                if row["event_type"] == "mla_spouse_status_attested_draft":
                    relationship = payload.get("relationship_document_id")
                    order = payload.get("order_document_id")
                    member = payload.get("member_party_id")
                    if (
                        not isinstance(relationship, str)
                        or not isinstance(order, str)
                        or relationship == order
                        or docs != [relationship, order]
                        or not isinstance(member, str)
                        or member == payload.get("party_id")
                        or not self.conn.execute("SELECT 1 FROM party WHERE id=?", (member,)).fetchone()
                        or not all(
                            isinstance(payload.get(key), str) and payload[key].strip()
                            for key in ("relationship_source_reference", "order_source_reference")
                        )
                    ):
                        continue
                if row["event_type"] == "mla_fictional_bureau_indicator":
                    report = self.conn.execute(
                        "SELECT party_id FROM credit_report WHERE id=?", (payload.get("credit_report_id"),)
                    ).fetchone()
                    received = self.conn.execute(
                        "SELECT payload FROM event WHERE application_id=? "
                        "AND event_type='credit_report_received' AND occurred_at=?",
                        (app, row["occurred_at"]),
                    ).fetchall()
                    if (
                        not report
                        or report[0] != payload.get("party_id")
                        or not any(
                            json.loads(item[0]).get("credit_report_id") == payload.get("credit_report_id")
                            and json.loads(item[0]).get("party_id") == payload.get("party_id")
                            and json.loads(item[0]).get("source") == "third_party"
                            for item in received
                        )
                    ):
                        continue
                if any(not self.conn.execute("SELECT 1 FROM document WHERE id=?", (doc,)).fetchone() for doc in docs):
                    continue
                out.append({"id": row["event_id"], "kind": row["event_type"], "payload": payload})
            except (ValueError, TypeError):
                continue
        return out

    def respa_executed_amount(self, request_id: str, as_of: date) -> dict | None:
        row = self.conn.execute(
            "SELECT term_set_id, amount, rate, recorded_at FROM term_set WHERE credit_request_id=? "
            "AND stage='executed' ORDER BY term_set_id DESC LIMIT 1",
            (request_id,),
        ).fetchone()
        if not row:
            return None
        try:
            recorded = datetime.fromisoformat(row["recorded_at"])
            if recorded.tzinfo is None or recorded.astimezone(ZoneInfo("America/Chicago")).date() > as_of:
                return None
        except (TypeError, ValueError):
            return None
        return {"term_set_id": row["term_set_id"], "amount": row["amount"], "rate": row["rate"]}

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

    def request_document_linked(self, request_id: str, document_id: str, attribute: str, as_of: date) -> bool:
        fact = self.facts.get("credit_request", request_id, attribute)
        if not fact or not fact.collected_at:
            return False
        try:
            collected = datetime.fromisoformat(fact.collected_at)
        except (ValueError, TypeError):
            return False
        if collected.tzinfo is None:
            return False
        application = self.parent("credit_request", request_id, "application")
        rows = self.conn.execute(
            "SELECT payload, occurred_at, recorded_at FROM event WHERE application_id = ? "
            "AND event_type = 'application_document_recorded'",
            (application,),
        ).fetchall()
        for row in rows:
            try:
                occurred = datetime.fromisoformat(row["occurred_at"])
                recorded = datetime.fromisoformat(row["recorded_at"])
                if (
                    json.loads(row["payload"]).get("document_id") == document_id
                    and occurred.tzinfo is not None
                    and recorded.tzinfo is not None
                    and occurred.date() <= as_of
                    and recorded.date() <= as_of
                    and occurred <= collected
                    and recorded <= collected
                ):
                    return True
            except (ValueError, TypeError, AttributeError):
                continue
        return False

    def verified_ybs_owner_inventory(self, request_id: str, as_of: date):
        """Reuse the document and booked-event verification for YBS reporting."""
        from types import SimpleNamespace

        from los.services.ybs_owners import verified_owner_inventory

        application = self.parent("credit_request", request_id, "application")
        if application is None:
            return None
        rt = SimpleNamespace(conn=self.conn, store=self.facts, params=self.params, clock=self.params.clock)
        try:
            now = self.params.clock.now()
            result = verified_owner_inventory(rt, application, request_id, now)
            if result is None or result[4].value.astimezone(ZoneInfo("America/Chicago")).date() != as_of:
                return None
            subject, fact, owners, _, _, _ = result
            flags = fact.value
            if flags.get("complete") is not True or any(
                flags.get(key) is not False for key in ("ambiguous_control", "overlap", "mixed_structure")
            ):
                return None
            return subject, [(owner[1], owner[2], owner[3]) for owner in owners.values()]
        except (sqlite3.Error, ValueError, TypeError, KeyError, AttributeError):
            return None

    def flood_order_evidence(self, request_id: str, building_id: str, form_id: str, as_of: date) -> dict | None:
        """Use the completion service's read-only verifier for this request and building."""
        from types import SimpleNamespace

        from los.deadlines.flood_duties import active_duties
        from los.services.flood_completion import current_order_evidence

        if type(as_of) is not date or not all(isinstance(x, str) and x for x in (request_id, building_id, form_id)):
            return None
        app = self.parent("credit_request", request_id, "application")
        if app is None:
            return None
        rt = SimpleNamespace(conn=self.conn, store=self.facts, params=self.params, clock=self.params.clock)
        try:
            duties = [
                d
                for d in active_duties(rt, app)
                if d.rule_id == "DL-26" and d.request_id == request_id and d.building_id == building_id
            ]
            if len(duties) != 1:
                return None
            rows = self.conn.execute(
                "SELECT deadline_id FROM deadline WHERE application_id=? AND class='M' "
                "AND deadline_rule_id='DL-26' AND trigger_event_id=? AND subject_id=?",
                (app, duties[0].trigger.event_id, request_id),
            ).fetchall()
            if len(rows) != 1:
                return None
            evidence = current_order_evidence(rt, app, rows[0]["deadline_id"])
            if not evidence or evidence["flood_determination_id"] != form_id:
                return None
            recorded = datetime.fromisoformat(evidence["recorded_at"])
            if recorded.tzinfo is None or recorded.astimezone(ZoneInfo("America/Chicago")).date() > as_of:
                return None
            return evidence
        except (sqlite3.Error, ValueError, TypeError, KeyError, AttributeError):
            return None

    def flood_completion_date(self, request_id: str, building_id: str, form_id: str, as_of: date) -> date | None:
        from types import SimpleNamespace

        from los.services.flood_completion import current_completion_date

        app = self.parent("credit_request", request_id, "application")
        if app is None:
            return None
        rt = SimpleNamespace(conn=self.conn, store=self.facts, params=self.params, clock=self.params.clock)
        try:
            return current_completion_date(rt, app, request_id, building_id, form_id, as_of)
        except (sqlite3.Error, ValueError, TypeError, KeyError, AttributeError):
            return None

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

    def raw_outcome(self, rule_id: str, subject_id: str) -> Result | None:
        determination = determinations.current(self.conn, rule_id, subject_id)
        return determination.to_result() if determination else None

    def outcome(self, rule_id: str, subject_id: str) -> Result | None:
        determination = determinations.current(self.conn, rule_id, subject_id)
        if determination is None:
            return None
        effective = determinations.effective_outcome(self.conn, rule_id, subject_id)
        return determination.to_result(effective)
